"use client"

import { useEffect, useRef, useState } from "react"
import { identifyPhoto, IdentifyResponse } from "../lib/api"

const MAX_MB = 15

type Props = {
  make: string
  model: string
  onPick: (make: string, model: string) => void
}

// Optional shortcut above the questions: a photo gives three likely models, and tapping one fills in brand and model.
export default function PhotoIdentify({ make, model, onPick }: Props) {
  const [preview, setPreview] = useState("")
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState("")
  const [result, setResult] = useState<IdentifyResponse | null>(null)
  const [dragging, setDragging] = useState(false)
  const running = useRef<AbortController | null>(null)

  useEffect(() => {
    if (!preview) return
    return () => URL.revokeObjectURL(preview)
  }, [preview])

  useEffect(() => () => running.current?.abort(), [])

  async function handleFile(file: File | undefined) {
    if (!file) return
    running.current?.abort()
    setResult(null)
    setMessage("")
    if (file.size > MAX_MB * 1024 * 1024) {
      setPreview("")
      setMessage(`That photo is over ${MAX_MB} MB. Please try a smaller one.`)
      return
    }
    setPreview(URL.createObjectURL(file))
    setLoading(true)
    const controller = new AbortController()
    running.current = controller
    try {
      const found = await identifyPhoto(file, controller.signal)
      if (running.current !== controller) return
      setResult(found)
      if (!found.found_car) setMessage("We couldn't spot a car in that photo. Try one with the whole car in frame.")
    } catch {
      if (controller.signal.aborted) return
      setMessage("We couldn't read that photo. Try another one, or just answer the questions below.")
    }
    setLoading(false)
  }

  function reset() {
    running.current?.abort()
    setPreview("")
    setResult(null)
    setMessage("")
    setLoading(false)
  }

  const candidates = result?.found_car ? result.candidates : []

  return (
    <section className="rounded-xl border border-line bg-panel p-5 md:p-6">
      <h2 className="font-display text-xl font-bold leading-8 md:text-2xl">
        Got a photo of it?
        <span className="ml-2 font-sans text-sm font-normal text-ink3">optional</span>
      </h2>
      <p className="mt-0.5 text-sm leading-6 text-ink3">
        We&apos;ll try to work out the model. Audi, BMW, Mercedes, Opel, Porsche and VW for now. Your photo isn&apos;t saved.
      </p>

      {!preview ? (
        <label
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            handleFile(e.dataTransfer.files[0])
          }}
          className={`mt-4 block cursor-pointer rounded-lg border border-dashed px-4 py-7 text-center text-sm transition ${
            dragging ? "border-accent bg-accent/10 text-ink" : "border-line text-ink2 hover:border-ink3 hover:text-ink"
          }`}
        >
          <span className="font-semibold text-ink">Choose a photo</span> or drop it here
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="sr-only"
            onChange={(e) => {
              handleFile(e.target.files?.[0])
              e.target.value = ""
            }}
          />
        </label>
      ) : (
        <div className="mt-4 flex flex-col gap-4 sm:flex-row">
          {/* a local preview of the visitor's own file, which next/image can't optimise */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={preview} alt="Your photo" className="h-40 w-full rounded-lg object-cover sm:w-56" />

          <div className="min-w-0 flex-1" aria-live="polite">
            {loading ? <p className="text-sm text-ink2">Looking at your photo…</p> : null}

            {candidates.length ? (
              <>
                <p className="text-sm font-medium text-ink2">
                  {result?.sure ? "Our best guess. Tap the right one:" : "We're not sure about this one. Is it one of these?"}
                </p>
                <div className="mt-2 space-y-2">
                  {candidates.map((c) => {
                    const active = c.make === make && c.model === model
                    const percent = Math.round(c.confidence * 100)
                    return (
                      <button
                        key={`${c.make}-${c.model}`}
                        type="button"
                        aria-pressed={active}
                        onClick={() => onPick(c.make, c.model)}
                        className={`relative block w-full overflow-hidden rounded-md border px-3.5 py-2 text-left text-sm transition ${
                          active ? "border-accent font-semibold text-accent" : "border-line bg-ground text-ink hover:border-ink3"
                        }`}
                      >
                        <span aria-hidden="true" className="absolute inset-y-0 left-0 bg-accent/15" style={{ width: `${percent}%` }} />
                        <span className="relative flex justify-between gap-3">
                          <span className="truncate">
                            {c.make} {c.model}
                          </span>
                          <span className="tabular-nums text-ink3">{percent < 1 ? "<1" : percent}%</span>
                        </span>
                      </button>
                    )
                  })}
                </div>
                <p className="mt-2 text-xs leading-5 text-ink3">Not one of these? Just answer the questions below.</p>
              </>
            ) : null}

            {message ? <p className="text-sm leading-6 text-ink2">{message}</p> : null}

            <button type="button" onClick={reset} className="mt-2 text-sm text-ink2 underline hover:text-ink">
              Use another photo
            </button>
          </div>
        </div>
      )}

      {!preview && message ? <p className="mt-3 text-sm leading-6 text-ink2">{message}</p> : null}
    </section>
  )
}
