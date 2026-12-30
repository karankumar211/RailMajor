import mark from "./mark.svg";
export default function Brand() {
  return (
    <a href="#top" className="brand" aria-label="RailOpt AI home">
      <img width="37" height="34" src={mark} alt="" />
      RailOpt <em>AI</em>
    </a>
  );
}
