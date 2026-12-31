import { useState } from "react";

const units = {weighted:"Weighted delay (priority-seconds)", weighted_delay:"Weighted delay (priority-seconds)", total_delay:"Total delay (s)", snapshot_fingerprint:"Snapshot fingerprint", train_id:"Train identifier", resource_id:"Resource identifier"};
const heading = key => units[key] ?? key.replaceAll("_"," ").replace(/^./, c=>c.toUpperCase());
const scalar = value => value == null ? "Not supplied" : typeof value === "boolean" ? (value ? "Yes" : "No") : String(value) || "Empty";

function Fields({value,names}) {
  if (value === null || typeof value !== "object") return scalar(value);
  const rows = Object.entries(value);
  if (!rows.length) return <span>No entries</span>;
  return <dl className="fields">{rows.map(([key, child]) => {
    const id = child?.train_id ?? child?.train ?? child?.resource_id ?? child?.id;
    const hint = typeof id === "string" ? " · "+(names?.text(id) ?? id) : "";
    const title = Array.isArray(value) ? "Item " + (Number(key)+1)+hint : heading(key);
    return child && typeof child==="object"
      ? <div key={key}><dt><Evidence title={title} value={child} names={names}/></dt><dd hidden/></div>
      : <div key={key}><dt>{title}</dt><dd title={scalar(child)}>{typeof child==="string" && names ? names.text(child) : scalar(child)}</dd></div>;
  })}</dl>;
}

export default function Evidence({title,value,names}) {
  const [open,setOpen] = useState(false);
  const count = Array.isArray(value) ? " · "+value.length+" items" : "";
  return <details className="evidence" onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary>{title}{count}</summary>
    {open && <Fields names={names} value={value}/>}
  </details>;
}
