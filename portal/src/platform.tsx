import { createContext, useContext, ReactNode } from "react";
import { REGISTRY, getTool } from "./tools/registry";
import { ToolDef } from "./tools/types";

interface PlatformValue {
  tools: ToolDef[];
  getTool: (id: string) => ToolDef | undefined;
}

const PlatformCtx = createContext<PlatformValue>({ tools: REGISTRY, getTool });

// Parent that owns the registry and exposes it to every child.
export function ToolPlatform({ children }: { children: ReactNode }) {
  return (
    <PlatformCtx.Provider value={{ tools: REGISTRY, getTool }}>
      {children}
    </PlatformCtx.Provider>
  );
}

export const usePlatform = () => useContext(PlatformCtx);
