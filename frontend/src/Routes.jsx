import { lazy, Suspense, useState, useEffect } from "react";

import "./design/base.css";
import Home from "./Home";
const Console = lazy(() => import("./Console"));
const Classic = lazy(() => import("./Classic"));
export default function App() {
  const [route, set] = useState(location.hash);
  useEffect(() => {
    const change = () => set(location.hash);
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  return (
    <Suspense fallback={<p role="status">Loading workspace…</p>}>
      {location.search.includes("classic") ? (
        <Classic />
      ) : route.startsWith("#/controller") ? (
        <Console />
      ) : (
        <Home />
      )}
    </Suspense>
  );
}
