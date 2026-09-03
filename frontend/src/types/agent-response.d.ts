import { AgentToolResult } from "./tools-result";

export interface AgentResponse {
  message: string;
  data: AgentToolResult[];
}
