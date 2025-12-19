import React from 'react';

export default function PrimaryButton({ children, className = '', ...props }) {
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-2 px-5 py-2.5 font-medium rounded-xl shadow-md bg-primary-600 text-white hover:-translate-y-0.5 active:scale-95 transform transition-all duration-150 ${className}`}
    >
      {children}
    </button>
  );
}
