interface SpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  text?: string;
}

const SIZE_STYLES: Record<'sm' | 'md' | 'lg', React.CSSProperties> = {
  sm: { width: '1rem', height: '1rem' },
  md: { width: '1.5rem', height: '1.5rem' },
  lg: { width: '2rem', height: '2rem' },
};

export function Spinner({ size = 'md', text = 'Loading...' }: SpinnerProps) {
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        ...SIZE_STYLES[size],
      }}
      role="status"
      aria-label={text}
    >
      <span
        className="spinner-border text-primary"
        style={{
          display: 'inline-block',
          width: '100%',
          height: '100%',
          verticalAlign: 'middle',
          border: '2px solid currentColor',
          borderRight: '2px solid transparent',
          borderRadius: '50%',
          animation: 'spin 0.75s linear infinite',
        }}
      />
      <span className="visually-hidden">{text}</span>
    </div>
  );
}
