"use client"

import { useRouter } from "next/navigation"
import { useId, useMemo, useRef, useState } from "react"
import { loadSearchIndex, searchCars } from "../lib/search"

type Index = Awaited<ReturnType<typeof loadSearchIndex>>

// The header's search: type "audi" or "a5", pick a brand or model, and the valuation form opens
// with it already chosen. Arrow keys move, Enter picks (the first result if none is marked),
// Escape closes. On phones it is a button that opens the field under the header.
export default function SiteSearch() {
  const router = useRouter()
  const listId = useId()
  const input = useRef<HTMLInputElement>(null)
  const [index, setIndex] = useState<Index>([])
  const [query, setQuery] = useState("")
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(-1)
  const [phoneOpen, setPhoneOpen] = useState(false)

  const hits = useMemo(() => searchCars(index, query), [index, query])
  const showList = open && query.trim() !== ""

  function load() {
    if (!index.length) loadSearchIndex().then(setIndex).catch(() => {})
  }

  function close() {
    setOpen(false)
    setActive(-1)
  }

  function go(href: string) {
    router.push(href)
    setQuery("")
    close()
    setPhoneOpen(false)
    input.current?.blur()
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Escape") {
      close()
      setPhoneOpen(false)
      input.current?.blur()
    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault() // keep the text cursor where it is
      if (!hits.length) return
      setOpen(true)
      const step = e.key === "ArrowDown" ? 1 : -1
      setActive((i) => (i + step + hits.length + (i < 0 && step < 0 ? 1 : 0)) % hits.length)
    } else if (e.key === "Enter") {
      const hit = hits[active] ?? hits[0]
      if (showList && hit) {
        e.preventDefault()
        go(hit.href)
      }
    }
  }

  return (
    <div className="ml-auto sm:relative sm:ml-0 sm:max-w-[420px] sm:flex-1">
      <button
        type="button"
        aria-label="Search a brand or model"
        aria-expanded={phoneOpen}
        onClick={() => {
          setPhoneOpen((v) => !v)
          // the field is shown by this same click, so focus it once it exists on screen
          requestAnimationFrame(() => input.current?.focus())
        }}
        className="grid h-9 w-9 place-items-center rounded-[var(--radius)] border border-line text-ink2 transition hover:border-ink3 hover:text-ink sm:hidden"
      >
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3.6-3.6" />
        </svg>
      </button>

      {/* phones: a row under the header (the header is the positioned parent); wider screens: in the header */}
      <div
        className={`${phoneOpen ? "block" : "hidden"} absolute inset-x-0 top-full border-b border-line bg-ground px-[var(--gutter)] py-2 sm:static sm:block sm:border-0 sm:bg-transparent sm:p-0`}
      >
        <div className="relative">
          <input
            ref={input}
            type="search"
            role="combobox"
            aria-label="Search a brand or model"
            aria-expanded={showList}
            aria-controls={listId}
            aria-autocomplete="list"
            aria-activedescendant={showList && active >= 0 ? `${listId}-${active}` : undefined}
            autoComplete="off"
            spellCheck={false}
            placeholder="Search a brand or model"
            value={query}
            onFocus={() => {
              load()
              setOpen(true)
            }}
            onBlur={close}
            onChange={(e) => {
              setQuery(e.target.value)
              setOpen(true)
              setActive(-1)
            }}
            onKeyDown={onKeyDown}
            className="search-input"
          />

          {showList ? (
            <ul id={listId} role="listbox" aria-label="Brands and models" className="search-list">
              {hits.map((hit, i) => (
                <li
                  key={hit.href}
                  id={`${listId}-${i}`}
                  role="option"
                  aria-selected={i === active}
                  // mousedown would take the focus from the field and close the list before the click lands
                  onMouseDown={(e) => e.preventDefault()}
                  onMouseEnter={() => setActive(i)}
                  onClick={() => go(hit.href)}
                  className="search-option"
                >
                  <span className="min-w-0 truncate font-medium">{hit.label}</span>
                  <span className="t-meta">{hit.meta}</span>
                </li>
              ))}
              {!hits.length && index.length ? (
                <li className="search-option !cursor-default text-ink3">No brand or model called “{query.trim()}”</li>
              ) : null}
            </ul>
          ) : null}
        </div>
      </div>
    </div>
  )
}
