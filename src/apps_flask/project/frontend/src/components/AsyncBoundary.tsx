import { ReactNode } from "react";
import { AsyncState } from "../api/useAsync";
import { ErrorState, Spinner } from "./ui";

export function AsyncBoundary({
  state,
  children,
}: {
  state: AsyncState<unknown> & { refetch?: () => void };
  children?: ReactNode;
}) {
  if (state.status === "loading") return <Spinner />;
  if (state.status === "error")
    return <ErrorState message={state.error} onRetry={state.refetch} />;
  return <>{children}</>;
}
