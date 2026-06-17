interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="bg-red-950 border border-red-800 rounded-lg p-4 flex items-start justify-between gap-4">
      <p className="text-red-300 text-sm">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="shrink-0 text-xs text-red-400 hover:text-red-200 underline"
        >
          Retry
        </button>
      )}
    </div>
  );
}
