// Layout for the income -> expense flow diagram (pure geometry, no drawing).
// Left: income sources. Right: where the money went. Both sides always add up to the same total:
// a surplus becomes a "left over" bar on the right, a deficit a "from savings" bar on the left.

export interface FlowInput { key: string; label: string; amount: number }
export interface FlowNode extends FlowInput { y: number; h: number; cy: number; share: number }
export interface FlowLink { d: string; side: 'in' | 'out'; index: number }
export interface FlowLayout {
  width: number
  height: number
  barWidth: number
  leftX: number
  centerX: number
  rightX: number
  incomes: FlowNode[]
  outgos: FlowNode[]
  center: { y: number; h: number }
  links: FlowLink[]
  total: number
}

const MIN_BAR = 12
const GAP = 8

// Stacks the items vertically so that heights are proportional to amounts (with a minimum
// height so tiny items stay visible) and the whole stack fills `usable` pixels.
const stack = (items: FlowInput[], total: number, usable: number, top: number): FlowNode[] => {
  if (!items.length || total <= 0) return []
  const room = Math.max(usable - GAP * (items.length - 1), items.length * MIN_BAR)
  const raw = items.map(i => Math.max((i.amount / total) * room, MIN_BAR))
  const scale = room / raw.reduce((a, b) => a + b, 0)
  let y = top
  return items.map((item, i) => {
    const h = raw[i] * scale
    const node = { ...item, y, h, cy: y + h / 2, share: item.amount / total }
    y += h + GAP
    return node
  })
}

const ribbon = (x0: number, y0a: number, y0b: number, x1: number, y1a: number, y1b: number) => {
  const mid = (x0 + x1) / 2
  return `M${x0},${y0a} C${mid},${y0a} ${mid},${y1a} ${x1},${y1a} L${x1},${y1b} C${mid},${y1b} ${mid},${y0b} ${x0},${y0b} Z`
}

export const buildFlow = (
  incomes: FlowInput[],
  outgos: FlowInput[],
  extras: { deficitLabel: string; surplusLabel: string },
  width = 360,
  height = 420,
): FlowLayout => {
  const clean = (list: FlowInput[]) => list.filter(i => i.amount > 0).sort((a, b) => b.amount - a.amount)
  const inc = clean(incomes)
  const out = clean(outgos)
  const incomeTotal = inc.reduce((s, i) => s + i.amount, 0)
  const outgoTotal = out.reduce((s, i) => s + i.amount, 0)
  const total = Math.max(incomeTotal, outgoTotal)

  if (outgoTotal > incomeTotal) inc.push({ key: '__deficit', label: extras.deficitLabel, amount: outgoTotal - incomeTotal })
  if (incomeTotal > outgoTotal) out.push({ key: '__surplus', label: extras.surplusLabel, amount: incomeTotal - outgoTotal })

  const barWidth = 10
  const leftX = 0
  const centerX = width / 2 - barWidth / 2
  const rightX = width - barWidth
  const pad = 6
  const usable = height - pad * 2

  const leftNodes = stack(inc, total, usable, pad)
  const rightNodes = stack(out, total, usable, pad)

  // The center bar spans the same vertical range for both sides
  const centerTop = pad
  const centerH = usable
  const links: FlowLink[] = []

  const connect = (nodes: FlowNode[], side: 'in' | 'out') => {
    const used = nodes.reduce((s, n) => s + n.h, 0)
    const scale = centerH / used
    let y = centerTop
    nodes.forEach((n, index) => {
      const h = n.h * scale
      links.push({
        side,
        index,
        d: side === 'in'
          ? ribbon(leftX + barWidth, n.y, n.y + n.h, centerX, y, y + h)
          : ribbon(centerX + barWidth, y, y + h, rightX, n.y, n.y + n.h),
      })
      y += h
    })
  }
  connect(leftNodes, 'in')
  connect(rightNodes, 'out')

  return {
    width, height, barWidth, leftX, centerX, rightX,
    incomes: leftNodes, outgos: rightNodes,
    center: { y: centerTop, h: centerH },
    links, total,
  }
}
