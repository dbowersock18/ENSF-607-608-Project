import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

export interface Series {
  key: string
  name: string
  color: string // CSS value, normally a var(--series-n) token
  values: number[]
}

/** Evenly spaced ticks on clean numbers, from `min` up to at least `max`. */
export function niceTicks(max: number, count = 4, min = 0): number[] {
  if (max <= min) return [min]
  const rawStep = (max - min) / count
  const magnitude = 10 ** Math.floor(Math.log10(rawStep))
  const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= rawStep) ?? rawStep
  const ticks: number[] = []
  for (let v = min; v <= max + step * 0.999; v += step) ticks.push(Number(v.toFixed(6)))
  return ticks
}

/**
 * Path for a bar with rounded corners on its data end only; the baseline end stays
 * square. `horizontal` bars grow left-to-right, vertical bars grow bottom-up.
 */
export function barPath(x: number, y: number, w: number, h: number, r = 4, horizontal = false) {
  if (w <= 0 || h <= 0) return ''
  if (horizontal) {
    const rr = Math.min(r, w, h / 2)
    return `M${x},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y + h - rr}Q${x + w},${y + h} ${x + w - rr},${y + h}H${x}Z`
  }
  const rr = Math.min(r, h, w / 2)
  return `M${x},${y + h}V${y + rr}Q${x},${y} ${x + rr},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y + h}Z`
}

/** Tracks an element's content width so SVG charts can lay out in real pixels. */
export function useElementWidth(el: Ref<HTMLElement | null>, fallback = 600) {
  const width = ref(fallback)
  let observer: ResizeObserver | undefined

  onMounted(() => {
    if (!el.value) return
    width.value = el.value.clientWidth || fallback
    if (typeof ResizeObserver === 'undefined') return
    observer = new ResizeObserver(([entry]) => {
      if (entry) width.value = Math.max(240, entry.contentRect.width)
    })
    observer.observe(el.value)
  })

  onBeforeUnmount(() => observer?.disconnect())

  return width
}
