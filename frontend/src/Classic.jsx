import { Provider } from "react-redux";
import { store } from "./app/store";
import { ThemeProvider } from "./context/ThemeContext";
import "./styles/tokens.css";
import Classic from "./App";
export default function Legacy() {
  return (
    <Provider store={store}>
      <ThemeProvider>
        <Classic />
      </ThemeProvider>
    </Provider>
  );
}
