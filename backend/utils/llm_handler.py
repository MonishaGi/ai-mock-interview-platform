# llm_handler.py
import logging
import re
import time
from pathlib import Path

import config

logger = logging.getLogger(__name__)

try:
    from gpt4all import GPT4All
except Exception:
    GPT4All = None
    logger.warning("gpt4all import failed; GPT capabilities disabled until proper package is installed.")

class LLMHandler:
    def __init__(self):
        self.model = None

    def load_model(self):
        """Load the GPT4All model lazily."""
        if self.model is not None:
            return

        if GPT4All is None:
            raise RuntimeError("GPT4All binding not available. Install the appropriate package.")

        model_path = Path(config.LLM_MODEL_PATH)
        if not model_path.exists():
            raise FileNotFoundError(f"LLM model file not found: {model_path}")

        init_kwargs = {}
        try:
            init_kwargs["n_threads"] = config.LLM_NUM_THREADS
        except Exception:
            pass

        # IMPORTANT: gpt4all expects model_name to be the filename (e.g. "orca-mini-3b-gguf2-q4_0.gguf")
        # and model_path to be the directory containing that file.
        model_dir = str(model_path.parent)
        model_name = str(model_path.name)

        try:
            # Try the most explicit signature: provide both model_name (filename) and model_path (directory).
            # Do NOT allow automatic download by default (safer). If you want automatic download, set allow_download=True.
            self.model = GPT4All(
                model_name=model_name,
                model_path=model_dir,
                allow_download=False,
                **init_kwargs
            )
            logger.info(f"LLM model loaded successfully from {model_dir}/{model_name}")
        except Exception as e:
            # If the explicit directory+name approach fails, try the simple path-only fallback (some versions accept this).
            logger.warning(f"Explicit GPT4All init failed: {e}. Trying fallback by passing file path directly.")
            try:
                self.model = GPT4All(str(model_path), **init_kwargs)
                logger.info("LLM model loaded successfully using fallback file-path signature.")
            except Exception as e2:
                logger.error(f"Failed to load LLM model using both approaches: {e2}")
                # Re-raise to let callers handle fallback behavior (your get_llm_handler wrapper will catch it)
                raise


    # helper: normalize various possible model outputs to a string
    def _normalize_model_output(self, resp):
        if resp is None:
            return ""
        if isinstance(resp, str):
            return resp
        if isinstance(resp, dict):
            if "text" in resp:
                return resp["text"]
            if "choices" in resp and resp["choices"]:
                return resp["choices"][0].get("text", "")
        return str(resp)

    def generate_questions(self, job_role, job_description, interview_type, num_questions=10):
        if self.model is None:
            # try to load model; caller should handle exceptions if model missing
            try:
                self.load_model()
            except Exception as e:
                logger.error(f"LLM load failed: {e}")
                return self._get_fallback_questions(interview_type, job_role, num_questions)

        prompt = self._build_question_prompt(job_role, job_description, interview_type, num_questions)

        try:
            t0 = time.time()
            raw = self.model.generate(
                prompt,
                max_tokens=config.LLM_MAX_TOKENS,
                temp=config.LLM_TEMPERATURE,
                top_p=config.LLM_TOP_P
            )
            elapsed = time.time() - t0
            logger.info(f"LLM generate took {elapsed:.2f}s (initial try)")

            response = self._normalize_model_output(raw)
            questions = self._parse_questions(response, num_questions=num_questions)

            if len(questions) < num_questions:
                logger.info(f"Parsed {len(questions)} questions, expected {num_questions}. Retrying deterministically.")
                retry_prompt = prompt + "\n\nIMPORTANT: Output only numbered questions (1., 2., ...), exactly one per line. No preamble."
                t1 = time.time()
                retry_temp = getattr(config, "LLM_RETRY_TEMPERATURE", 0.15)
                retry_top_p = getattr(config, "LLM_RETRY_TOP_P", 0.9)
                raw2 = self.model.generate(
                    retry_prompt,
                    max_tokens=config.LLM_MAX_TOKENS,
                    temp=retry_temp,
                    top_p=retry_top_p
                )
                elapsed2 = time.time() - t1
                logger.info(f"LLM generate took {elapsed2:.2f}s (retry)")
                response2 = self._normalize_model_output(raw2)
                questions = self._parse_questions(response2, num_questions=num_questions)

            if len(questions) < num_questions:
                logger.info(f"Only {len(questions)} parsed after retry — filling with fallback questions.")
                fallback = self._get_fallback_questions(interview_type, job_role, num_questions)
                combined = questions + [q for q in fallback if q not in questions]
                questions = combined[:num_questions]

            final = [q.strip() for q in questions if q and len(q.strip()) > 0]

            if len(final) < num_questions:
                fallback = self._get_fallback_questions(interview_type, job_role, num_questions)
                for q in fallback:
                    if q not in final:
                        final.append(q)
                    if len(final) >= num_questions:
                        break

            # detect truncated last question and attempt completion
            if final:
                last_q = final[-1]
                if self._looks_truncated(last_q):
                    logger.info("Detected possibly truncated last question; attempting quick completion.")
                    try:
                        completed = self._complete_question_partial(last_q, interview_type, job_role)
                        if completed and len(completed.split()) >= 3:
                            final[-1] = completed
                        else:
                            final[-1] = self._get_fallback_questions(interview_type, job_role, 1)[0]
                    except Exception as e:
                        logger.warning(f"Quick completion failed: {e}")
                        final[-1] = self._get_fallback_questions(interview_type, job_role, 1)[0]

            final = [q.strip() for q in final][:num_questions]
            return final[:num_questions]

        except Exception as e:
            logger.error(f"Error generating questions: {e}")
            return self._get_fallback_questions(interview_type, job_role, num_questions)

    def generate_ideal_answer(self, question, job_role, job_description):
        if self.model is None:
            try:
                self.load_model()
            except Exception as e:
                logger.error(f"LLM load failed: {e}")
                return "Provide a clear, structured answer with specific examples."

        job_ctx = (job_description or "")[:600].replace("\n", " ").strip()

        prompt = f"""
Write a strong 3–4 sentence ideal answer for this interview question.

Question: {question}
Role: {job_role}
Context: {job_ctx}

Rules:
- No AI disclaimers or meta commentary.
- Be specific and practical.
- Include an example or concise metric when possible.
- Keep it professional and actionable.

Ideal Answer:
"""

        try:
            t0 = time.time()
            raw = self.model.generate(prompt, max_tokens=140, temp=0.20, top_p=0.9)
            logger.info(f"LLM generate (ideal answer) took {time.time() - t0:.2f}s")
            return self._normalize_model_output(raw).strip()
        except Exception as e:
            logger.error(f"Error generating ideal answer: {e}")
            return "Provide a clear, structured answer with specific examples."


    # --- feedback, helpers and parsers same as your original but using normalized outputs ---
    def generate_feedback(self, question, user_answer, ideal_answer, score):
        MAX_ANSWER_CHARS = 400
        user_ans_snippet = (user_answer or "")[:MAX_ANSWER_CHARS].replace("\n", " ").strip()
        ideal_ans_snippet = (ideal_answer or "")[:400].replace("\n", " ").strip()

        prompt = f"""Analyze this interview answer and provide 3 specific improvement suggestions:

Question: {question}
User's Answer: {user_ans_snippet}
Expected Answer (short): {ideal_ans_snippet}
Score: {score}/100

Provide feedback as 3 bullet points focusing on:
1. Content and relevance
2. Structure and clarity
3. Communication style

Feedback:"""

        try:
            t0 = time.time()
            raw = self.model.generate(prompt, max_tokens=200, temp=0.25, top_p=0.85)
            logger.info(f"LLM generate (feedback) took {time.time() - t0:.2f}s")
            return self._parse_feedback(self._normalize_model_output(raw))
        except Exception as e:
            logger.error(f"Error generating feedback: {e}")
            return self._get_fallback_feedback(score)

    # Below: parsers, fallback questions, and helpers (copied/adapted from your original)
    def _build_question_prompt(self, job_role, job_description, interview_type, num_questions):
        jd_snippet = job_description[:800] if job_description else "No specific job description provided."
        prompt = f"""You are an expert interviewer. Generate exactly {num_questions} {interview_type} interview questions for a {job_role} position.

Job Description:
{jd_snippet}

Requirements:
- Generate exactly {num_questions} questions
- Each question should be numbered (1., 2., etc.)
- Questions should be relevant to the role and job description
- Mix of difficulty levels
- No preamble, just the numbered questions

Questions:"""
        return prompt

    def _parse_questions(self, response, num_questions=None):
        if not response:
            return []
        text = response.strip()
        questions = []
        pattern = re.compile(r'(?m)^\s*(?:Q?\d+[\.\)\:])\s*(.+)$')
        for m in pattern.finditer(text):
            q = m.group(1).strip()
            if len(q) > 8:
                questions.append(q)
        if num_questions and len(questions) < num_questions:
            for line in text.splitlines():
                line = line.strip()
                if len(line) > 15 and not re.match(r'^(?:\d+[\.\)\:])', line):
                    if line.lower().startswith('questions:') or line.lower().startswith('requirements:'):
                        continue
                    if line not in questions:
                        questions.append(line)
                        if num_questions and len(questions) >= num_questions:
                            break
        if num_questions and len(questions) < num_questions:
            sentences = re.split(r'(?<=[\.\?\!])\s+', text)
            for s in sentences:
                s = s.strip()
                if len(s) > 20 and s not in questions:
                    questions.append(s)
                    if len(questions) >= (num_questions or len(questions)):
                        break
        final = []
        for q in questions:
            q = q.strip()
            if q and q not in final:
                final.append(q)
            if num_questions and len(final) >= num_questions:
                break
        return final

    def _parse_feedback(self, response):
        lines = [l.strip("-•* ") for l in response.split("\n") if l.strip()]
        unique = []
        for line in lines:
            if line not in unique and len(line) > 10:
                unique.append(line)

        if len(unique) < 3:
            templates = [
                "Add more specific examples to strengthen your answer.",
                "Improve structure using the STAR method.",
                "Try to give clearer, more concise responses."
            ]
            for t in templates:
                if len(unique) < 3:
                    unique.append(t)

        return unique[:3]


    def _get_fallback_questions(self, interview_type, job_role, num_questions):
        templates = {
            'Technical': [
                f"Describe your experience with the core technologies required for this {job_role} role.",
                f"Walk me through your approach to solving a complex technical problem you've encountered.",
                f"How do you stay updated with the latest developments in your field?",
                f"Describe a challenging project you worked on and your specific contributions.",
                f"How do you approach debugging and troubleshooting issues?",
                f"What testing strategies do you employ in your work?",
                f"Explain a technical concept from your field to a non-technical person.",
                f"How do you handle technical disagreements with team members?",
                f"What's your experience with version control and collaboration tools?",
                f"Describe a time when you had to learn a new technology quickly."
            ],
            'HR': [
                f"Why are you interested in this {job_role} position?",
                "What are your greatest strengths and weaknesses?",
                "Where do you see yourself in 5 years?",
                "Why should we hire you?",
                "Describe a time when you faced a challenge at work and how you handled it.",
                "How do you handle stress and pressure?",
                "What motivates you in your work?",
                "Describe your ideal work environment.",
                "How do you handle constructive criticism?",
                "What are your salary expectations?"
            ],
            'Behavioral': [
                "Tell me about a time when you demonstrated leadership.",
                "Describe a situation where you had to work with a difficult team member.",
                "Give an example of a goal you set and how you achieved it.",
                "Tell me about a time when you failed and what you learned.",
                "Describe a situation where you had to adapt to significant changes.",
                "Give an example of when you went above and beyond your job responsibilities.",
                "Tell me about a time when you had to make a difficult decision.",
                "Describe a situation where you had to manage multiple priorities.",
                "Give an example of how you've handled conflict in the workplace.",
                "Tell me about a time when you received difficult feedback."
            ]
        }
        questions = templates.get(interview_type, templates['Technical'])
        if num_questions <= len(questions):
            return questions[:num_questions]
        else:
            out = questions.copy()
            idx = 0
            while len(out) < num_questions:
                out.append(f"{questions[idx % len(questions)]} (additional)")
                idx += 1
            return out[:num_questions]

    def _get_fallback_feedback(self, score):
        if score >= 80:
            return [
                "Strong answer with good structure and relevant examples.",
                "Consider adding more specific metrics or outcomes to strengthen your response.",
                "Excellent communication style, maintain this clarity in future responses."
            ]
        elif score >= 60:
            return [
                "Good foundation, but add more specific examples from your experience.",
                "Structure your answer with a clearer beginning, middle, and end.",
                "Include quantifiable results or outcomes to make your answer more compelling."
            ]
        else:
            return [
                "Provide more specific examples and details relevant to the question.",
                "Use the STAR method (Situation, Task, Action, Result) to structure your answer.",
                "Practice articulating your thoughts more clearly and concisely."
            ]

    def _looks_truncated(self, s: str) -> bool:
        if not s or not s.strip():
            return True
        s = s.strip()
        words = s.split()
        if len(words) <= 3:
            return True
        incomplete_tokens = {'some', 'any', 'how', 'what', 'which', 'when', 'where', 'describe', 'explain', 'list',
                             'name', 'tell', 'about', 'of'}
        if words[-1].lower().strip(',.?') in incomplete_tokens:
            return True
        if s.endswith(':') or s.lower().endswith('question'):
            return True
        if len(words[-1]) <= 2:
            stopwords = {'the', 'and', 'for', 'with', 'not', 'but', 'you', 'are', 'our'}
            if words[-1].lower() not in stopwords:
                return True
        return False

    def _complete_question_partial(self, partial, interview_type, job_role):
        """Send a small deterministic prompt to the model to complete a truncated question.
        More robust: larger max_tokens for the completion and slightly higher temperature.
        """
        completion_prompt = (
            f"Complete and rewrite ONLY this interview question so it is a full, clear question relevant to a "
            f"{interview_type} {job_role} role. Keep it to one sentence and do not add numbering or extra text.\n\n"
            f"Partial question: \"{partial}\"\n\nComplete question:"
        )
        max_tokens = 80
        retry_temp = getattr(config, "LLM_RETRY_TEMPERATURE", 0.20)
        retry_top_p = getattr(config, "LLM_RETRY_TOP_P", 0.9)

        t0 = time.time()
        raw = self.model.generate(
            completion_prompt,
            max_tokens=max_tokens,
            temp=retry_temp,
            top_p=retry_top_p
        )
        logger.info(f"LLM generate (complete question) took {time.time()-t0:.2f}s")
        text = self._normalize_model_output(raw)
        for line in text.splitlines():
            line = line.strip()
            if line:
                line = re.sub(r'^\s*(?:\d+[\.\)\:]\s*)', '', line)
                line = re.sub(r'^(?:Question\s*[:\-]\s*|Q[:\-]\s*)', '', line, flags=re.I).strip()
                if not line.endswith('?') and not line.endswith('.'):
                    line = line + '?'
                return line
        return None


# Lazy factory - do not instantiate on import
_llm_handler = None

def get_llm_handler():
    global _llm_handler
    if _llm_handler is None:
        _llm_handler = LLMHandler()
    return _llm_handler



# so old code that does `from utils.llm_handler import llm_handler` keeps working.
class _LazyLLMProxy:
    def __init__(self):
        self._inst = None

    def _ensure(self):
        if self._inst is None:
            # use the factory to create without forcing app crash on import
            self._inst = get_llm_handler()

    def __getattr__(self, name):
        # Called when an attribute is accessed; ensure real instance exists first
        self._ensure()
        return getattr(self._inst, name)

    def __repr__(self):
        if self._inst is None:
            return "<Lazy llm_handler (not initialized)>"
        return repr(self._inst)

# Create the proxy instance that routes.imports expect
llm_handler = _LazyLLMProxy()














'''from gpt4all import GPT4All
import config
import logging

logger = logging.getLogger(__name__)

class LLMHandler:
    def __init__(self):
        self.model = None
        self.load_model()
    
    def load_model(self):
        """Load the GPT4All model"""
        try:
            model_path = str(config.LLM_MODEL_PATH)
            logger.info(f"Loading LLM model from {model_path}")
            self.model = GPT4All(
                model_name=config.LLM_MODEL_PATH.name,
                model_path=str(config.LLM_MODEL_PATH.parent),
                allow_download=False
            )
            logger.info("LLM model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading LLM model: {e}")
            raise
    
    def generate_questions(self, job_role, job_description, interview_type, num_questions=10):
        """Generate interview questions based on job details"""
        prompt = self._build_question_prompt(job_role, job_description, interview_type, num_questions)
        
        try:
            response = self.model.generate(
                prompt,
                max_tokens=config.LLM_MAX_TOKENS,
                temp=config.LLM_TEMPERATURE,
                top_p=config.LLM_TOP_P
            )
            questions = self._parse_questions(response)
            return questions[:num_questions]  # Ensure we return exactly num_questions
        except Exception as e:
            logger.error(f"Error generating questions: {e}")
            return self._get_fallback_questions(interview_type, job_role, num_questions)
    
    def generate_ideal_answer(self, question, job_role, job_description):
        """Generate an ideal answer for a question"""
        prompt = f"""Given the following interview question for a {job_role} position, provide a strong, concise answer (2-3 sentences):

Question: {question}

Job Context: {job_description[:500]}

Ideal Answer:"""
        
        try:
            response = self.model.generate(
                prompt,
                max_tokens=200,
                temp=0.5
            )
            return response.strip()
        except Exception as e:
            logger.error(f"Error generating ideal answer: {e}")
            return "Focus on relevant experience, specific examples, and quantifiable results. Demonstrate problem-solving skills and alignment with the role."
    
    def generate_feedback(self, question, user_answer, ideal_answer, score):
        """Generate feedback for user's answer"""
        prompt = f"""Analyze this interview answer and provide 3 specific improvement suggestions:

Question: {question}
User's Answer: {user_answer}
Expected Answer: {ideal_answer}
Score: {score}/100

Provide feedback as 3 bullet points focusing on:
1. Content and relevance
2. Structure and clarity
3. Communication style

Feedback:"""
        
        try:
            response = self.model.generate(
                prompt,
                max_tokens=300,
                temp=0.6
            )
            return self._parse_feedback(response)
        except Exception as e:
            logger.error(f"Error generating feedback: {e}")
            return self._get_fallback_feedback(score)
    
    def _build_question_prompt(self, job_role, job_description, interview_type, num_questions):
        """Build prompt for question generation"""
        jd_snippet = job_description[:800] if job_description else "No specific job description provided."
        
        prompt = f"""You are an expert interviewer. Generate exactly {num_questions} {interview_type} interview questions for a {job_role} position.

Job Description:
{jd_snippet}

Requirements:
- Generate exactly {num_questions} questions
- Each question should be numbered (1., 2., etc.)
- Questions should be relevant to the role and job description
- Mix of difficulty levels
- No preamble, just the numbered questions

Questions:"""
        
        return prompt
    
    def _parse_questions(self, response):
        """Parse questions from LLM response"""
        lines = response.strip().split('\n')
        questions = []
        
        for line in lines:
            line = line.strip()
            # Match patterns like "1.", "1)", "Q1:", etc.
            if line and (line[0].isdigit() or line.startswith('Q')):
                # Remove numbering
                question = line
                for prefix in ['Q', 'q']:
                    if question.startswith(prefix):
                        question = question[1:].lstrip('.:) ')
                        break
                # Remove leading digits and punctuation
                while question and (question[0].isdigit() or question[0] in '.:) '):
                    question = question[1:]
                
                if question and len(question) > 10:
                    questions.append(question.strip())
        
        return questions
    
    def _parse_feedback(self, response):
        """Parse feedback into structured format"""
        lines = [l.strip() for l in response.strip().split('\n') if l.strip()]
        suggestions = []
        
        for line in lines:
            # Remove bullet points and numbering
            cleaned = line.lstrip('•-*123456789.:) ')
            if cleaned and len(cleaned) > 10:
                suggestions.append(cleaned)
        
        # Ensure we have at least 3 suggestions
        while len(suggestions) < 3:
            suggestions.append("Continue practicing to improve your interview skills.")
        
        return suggestions[:3]
    
    def _get_fallback_questions(self, interview_type, job_role, num_questions):
        """Fallback questions if LLM fails"""
        templates = {
            'Technical': [
                f"Describe your experience with the core technologies required for this {job_role} role.",
                f"Walk me through your approach to solving a complex technical problem you've encountered.",
                f"How do you stay updated with the latest developments in your field?",
                f"Describe a challenging project you worked on and your specific contributions.",
                f"How do you approach debugging and troubleshooting issues?",
                f"What testing strategies do you employ in your work?",
                f"Explain a technical concept from your field to a non-technical person.",
                f"How do you handle technical disagreements with team members?",
                f"What's your experience with version control and collaboration tools?",
                f"Describe a time when you had to learn a new technology quickly."
            ],
            'HR': [
                f"Why are you interested in this {job_role} position?",
                "What are your greatest strengths and weaknesses?",
                "Where do you see yourself in 5 years?",
                "Why should we hire you?",
                "Describe a time when you faced a challenge at work and how you handled it.",
                "How do you handle stress and pressure?",
                "What motivates you in your work?",
                "Describe your ideal work environment.",
                "How do you handle constructive criticism?",
                "What are your salary expectations?"
            ],
            'Behavioral': [
                "Tell me about a time when you demonstrated leadership.",
                "Describe a situation where you had to work with a difficult team member.",
                "Give an example of a goal you set and how you achieved it.",
                "Tell me about a time when you failed and what you learned.",
                "Describe a situation where you had to adapt to significant changes.",
                "Give an example of when you went above and beyond your job responsibilities.",
                "Tell me about a time when you had to make a difficult decision.",
                "Describe a situation where you had to manage multiple priorities.",
                "Give an example of how you've handled conflict in the workplace.",
                "Tell me about a time when you received difficult feedback."
            ]
        }
        
        questions = templates.get(interview_type, templates['Technical'])
        return questions[:num_questions]
    
    def _get_fallback_feedback(self, score):
        """Fallback feedback if LLM fails"""
        if score >= 80:
            return [
                "Strong answer with good structure and relevant examples.",
                "Consider adding more specific metrics or outcomes to strengthen your response.",
                "Excellent communication style, maintain this clarity in future responses."
            ]
        elif score >= 60:
            return [
                "Good foundation, but add more specific examples from your experience.",
                "Structure your answer with a clearer beginning, middle, and end.",
                "Include quantifiable results or outcomes to make your answer more compelling."
            ]
        else:
            return [
                "Provide more specific examples and details relevant to the question.",
                "Use the STAR method (Situation, Task, Action, Result) to structure your answer.",
                "Practice articulating your thoughts more clearly and concisely."
            ]

# Global instance
llm_handler = LLMHandler()'''