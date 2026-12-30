import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { api } from "./shared";

import Brand from "../design/Brand";
export default function Login({ ready }) {
  const [create, setCreate] = useState(false),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  async function sign(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const r = await api(
        "auth/" + (create ? "register" : "login"),
        Object.fromEntries(new FormData(e.target)),
      );
      sessionStorage.setItem("rail16", r.access_token);
      ready(true);
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="entry">
      <div className="authPhoto">
        <Brand />
        <p>
          Railway traffic
          <br />
          decision support
        </p>
      </div>
      <form onSubmit={sign}>
        <Brand />
        <small>SYNTHETIC RAILWAY • CONTROLLER ACCESS</small>
        <h1>{create ? "Create local account" : "Sign in to your console"}</h1>
        <label>
          Username
          <input
            required
            name="username"
            minLength="3"
            autoComplete="username"
          />
        </label>
        <label>
          Password
          <input
            required
            name="password"
            minLength="4"
            type="password"
            autoComplete={create ? "new-password" : "current-password"}
          />
        </label>
        {message && <p role="alert">{message}</p>}
        <button disabled={busy}>
          {busy ? "Connecting…" : create ? "Register" : "Sign in"}{" "}
          <ArrowRight />
        </button>
        <button
          type="button"
          className="link"
          onClick={() => {
            setMessage("");
            setCreate(!create);
          }}
        >
          {create ? "Back to sign in" : "Create controller account"}
        </button>
        <p>Local research environment · Advisory only</p>
        <a href="#top">Back to project homepage</a>
      </form>
    </div>
  );
}
