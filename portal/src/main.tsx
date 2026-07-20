import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import { ToolPlatform } from "./platform";
import { ToastProvider } from "./ui/Toast";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ToastProvider>
      <ToolPlatform>
        <App />
      </ToolPlatform>
    </ToastProvider>
  </React.StrictMode>
);
