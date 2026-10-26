"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { CurvePoint } from "../lib/api"
import { watchColours } from "../lib/theme"

type Props = {
  points: CurvePoint[]
  currentKm: number
  currentPrice: number
}

function cssVar(name: string) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

/** "#ff5a2a" + 0.12 → "rgba(255,90,42,0.12)": the canvas can't use CSS colour-mix tints. */
function withAlpha(hex: string, alpha: number) {
  const h = hex.replace("#", "")
  const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h.slice(0, 6), 16)
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${alpha})`
}

export function interpolate(points: CurvePoint[], km: number): number {
  if (points.length === 0) return 0
  if (km <= points[0].mileage) return points[0].price
  const last = points[points.length - 1]
  if (km >= last.mileage) return last.price

  for (let i = 1; i < points.length; i++) {
    if (km <= points[i].mileage) {
      const a = points[i - 1]
      const b = points[i]
      const t = (km - a.mileage) / (b.mileage - a.mileage)
      return a.price + (b.price - a.price) * t
    }
  }
  return last.price
}

const PAD = { l: 62, r: 22, t: 18, b: 34 }

export default function DepreciationCurve({ points, currentKm, currentPrice }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [hoverKm, setHoverKm] = useState<number | null>(null)
  const [tip, setTip] = useState<{ x: number; y: number; km: number; price: number } | null>(null)

  const draw = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas || points.length === 0) return
    const ctx = canvas.getContext("2d")
    if (!ctx) return

    const dpr = window.devicePixelRatio || 1
    const w = canvas.clientWidth
    const h = canvas.clientHeight
    canvas.width = w * dpr
    canvas.height = h * dpr
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, w, h)

    const plotW = w - PAD.l - PAD.r
    const plotH = h - PAD.t - PAD.b
    const kmMax = points[points.length - 1].mileage

    const rawMax = Math.max(...points.map((p) => p.high ?? p.price)) * 1.08
    const yMax = Math.ceil(rawMax / 5000) * 5000

    const X = (km: number) => PAD.l + (km / kmMax) * plotW
    const Y = (v: number) => PAD.t + plotH - (v / yMax) * plotH

    const ink = cssVar("--ink")
    const ink3 = cssVar("--ink-3")
    const line = cssVar("--line")
    const accent = cssVar("--accent")
    const ground = cssVar("--ground")
    const bodyFont = "12px " + getComputedStyle(document.body).fontFamily

    // grid: horizontal only, recessive
    ctx.font = "11px " + getComputedStyle(document.body).fontFamily
    ctx.fillStyle = ink3
    ctx.strokeStyle = line
    ctx.lineWidth = 1
    const ySteps = 4
    for (let i = 0; i <= ySteps; i++) {
      const v = (yMax / ySteps) * i
      const y = Y(v) + 0.5
      ctx.globalAlpha = 0.55
      ctx.beginPath()
      ctx.moveTo(PAD.l, y)
      ctx.lineTo(w - PAD.r, y)
      ctx.stroke()
      ctx.globalAlpha = 1
      ctx.textAlign = "right"
      ctx.fillText(`${Math.round(v / 1000)}k`, PAD.l - 10, y + 4)
    }
    ctx.textAlign = "center"
    for (let km = 0; km <= kmMax; km += 50000) {
      ctx.fillText(km === 0 ? "0 km" : `${km / 1000}k`, X(km), h - 10)
    }

    const hasBand = points.every((p) => p.low !== undefined && p.high !== undefined)
    if (hasBand) {
      // the calibrated 80% band: 8 in 10 comparable cars are listed inside it
      ctx.beginPath()
      ctx.moveTo(X(points[0].mileage), Y(points[0].low as number))
      points.forEach((p) => ctx.lineTo(X(p.mileage), Y(p.low as number)))
      for (let i = points.length - 1; i >= 0; i--) ctx.lineTo(X(points[i].mileage), Y(points[i].high as number))
      ctx.closePath()
      ctx.fillStyle = withAlpha(accent, 0.14)
      ctx.fill()
    } else {
      // area fill under the curve
      const grad = ctx.createLinearGradient(0, PAD.t, 0, PAD.t + plotH)
      grad.addColorStop(0, withAlpha(accent, 0.16))
      grad.addColorStop(1, withAlpha(accent, 0))
      ctx.beginPath()
      ctx.moveTo(X(points[0].mileage), Y(points[0].price))
      points.forEach((p) => ctx.lineTo(X(p.mileage), Y(p.price)))
      ctx.lineTo(X(kmMax), PAD.t + plotH)
      ctx.lineTo(X(points[0].mileage), PAD.t + plotH)
      ctx.closePath()
      ctx.fillStyle = grad
      ctx.fill()
    }

    // the curve itself — the real model, steps and all
    ctx.beginPath()
    ctx.moveTo(X(points[0].mileage), Y(points[0].price))
    points.forEach((p) => ctx.lineTo(X(p.mileage), Y(p.price)))
    ctx.strokeStyle = accent
    ctx.lineWidth = 2
    ctx.stroke()

    // hover crosshair
    if (hoverKm !== null) {
      const hv = interpolate(points, hoverKm)
      const hx = X(hoverKm) + 0.5
      ctx.strokeStyle = ink3
      ctx.globalAlpha = 0.6
      ctx.setLineDash([3, 4])
      ctx.beginPath()
      ctx.moveTo(hx, PAD.t)
      ctx.lineTo(hx, PAD.t + plotH)
      ctx.stroke()
      ctx.setLineDash([])
      ctx.globalAlpha = 1
      ctx.beginPath()
      ctx.arc(X(hoverKm), Y(hv), 4.5, 0, Math.PI * 2)
      ctx.fillStyle = ink
      ctx.fill()
      ctx.lineWidth = 2
      ctx.strokeStyle = ground
      ctx.stroke()
    }

    // current-position marker
    const cy = Y(Math.min(currentPrice, yMax))
    ctx.beginPath()
    ctx.arc(X(Math.min(currentKm, kmMax)), cy, 7, 0, Math.PI * 2)
    ctx.fillStyle = accent
    ctx.fill()
    ctx.lineWidth = 2.5
    ctx.strokeStyle = ground
    ctx.stroke()

    // direct label on the marker
    ctx.font = "600 " + bodyFont
    ctx.fillStyle = ink
    const markerX = X(Math.min(currentKm, kmMax))
    ctx.textAlign = markerX > w - 140 ? "right" : "left"
    const lx = markerX + (ctx.textAlign === "left" ? 13 : -13)
    const ly = Math.max(cy - 11, PAD.t + 13)
    ctx.fillText("your car", lx, ly)
  }, [points, currentKm, currentPrice, hoverKm])

  useEffect(() => {
    draw()
    window.addEventListener("resize", draw)
    const stopWatching = watchColours(draw) // redraw in the new colours when the theme or accent changes
    return () => {
      window.removeEventListener("resize", draw)
      stopWatching()
    }
  }, [draw])

  function handleMove(e: React.MouseEvent<HTMLCanvasElement>) {
    const canvas = canvasRef.current
    if (!canvas || points.length === 0) return
    const rect = canvas.getBoundingClientRect()
    const x = e.clientX - rect.left
    const plotW = canvas.clientWidth - PAD.l - PAD.r
    const plotH = canvas.clientHeight - PAD.t - PAD.b
    const kmMax = points[points.length - 1].mileage
    const km = Math.round(((x - PAD.l) / plotW) * kmMax / 1000) * 1000

    if (km < 0 || km > kmMax) {
      setHoverKm(null)
      setTip(null)
      return
    }

    const price = interpolate(points, km)
    const rawMax = Math.max(...points.map((p) => p.high ?? p.price)) * 1.08
    const yMax = Math.ceil(rawMax / 5000) * 5000

    setHoverKm(km)
    setTip({
      x: PAD.l + (km / kmMax) * plotW,
      y: PAD.t + plotH - (price / yMax) * plotH,
      km,
      price,
    })
  }

  return (
    <div className="relative">
      <canvas
        ref={canvasRef}
        className="block h-[clamp(300px,42vh,440px)] w-full"
        onMouseMove={handleMove}
        onMouseLeave={() => {
          setHoverKm(null)
          setTip(null)
        }}
      />
      {tip ? (
        <div
          className="pointer-events-none absolute z-10 -translate-x-1/2 border border-line bg-ground px-3 py-2 text-xs text-ink2"
          style={{ left: tip.x, top: tip.y - 14, transform: "translate(-50%, -100%)" }}
        >
          {tip.km.toLocaleString()} km
          <span className="block text-sm font-semibold tabular-nums text-ink">
            EUR {Math.round(tip.price).toLocaleString()}
          </span>
        </div>
      ) : null}
    </div>
  )
}
