export function LoadingState({ message = "Loading…" }: { message?: string }) {
  return (
    <div className="flex items-center justify-center py-16 text-zinc-500 text-sm gap-2">
      <span className="w-4 h-4 border-2 border-zinc-600 border-t-blue-500 rounded-full animate-spin" />
      {message}
    </div>
  );
}
