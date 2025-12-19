import React from 'react';

export default function DecorativeBG() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <svg className="absolute top-0 left-1/2 transform -translate-x-1/2 -translate-y-1/3 opacity-40" width="1200" height="600" viewBox="0 0 1200 600" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="200" cy="500" r="300" fill="#0f172a" opacity="0.06" />
        <rect x="750" y="-60" width="420" height="120" rx="60" fill="#0f172a" opacity="0.06" />
        <circle cx="1100" cy="160" r="40" fill="#0f172a" opacity="0.08" />
      </svg>
    </div>
  );
}
