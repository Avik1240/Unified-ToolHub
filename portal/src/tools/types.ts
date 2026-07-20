import { ComponentType } from "react";

export type ToolKind = "instant" | "job";
export type ToolIcon = ComponentType<{ size?: number | string; className?: string }>;

export interface ToolDef {
  id: string;
  name: string;
  icon: ToolIcon;
  kind: ToolKind;
  category: string;        // e.g. Formatter, Security, Dev-ops, Media, Web, Docs
  tagline: string;
  capabilities: string[];
  component: ComponentType;
  soon?: boolean;
}
