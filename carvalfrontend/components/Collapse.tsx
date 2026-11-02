// Slides its content open and closed. Closed content stays mounted so it can animate, and is inert
// so keyboard users can't tab into what they can't see.
export default function Collapse({ open, children }: { open: boolean; children: React.ReactNode }) {
  return (
    <div className={`collapse-box ${open ? "is-open" : ""}`} inert={!open}>
      <div className="min-h-0 overflow-hidden">{children}</div>
    </div>
  )
}
