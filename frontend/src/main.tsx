import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { configureAmplify } from "./amplify-config";

configureAmplify();

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
