// Exercise the installed positioning middleware before the final device snap.
// Run with node overlay_arrow_geometry.cjs. No screenshots or host are needed.
const { computePosition, offset, shift, arrow } = require('@floating-ui/core')
const assert = require('node:assert/strict')

async function measure() {
  const cases = []
  for (const scale of [1, 1.25, 1.5, 2]) {
    for (const x of [1.25, 1.5, 1.75, 2, 2.25, 2.5, 25.25, 101.75, 102, 102.25, 102.5, 102.75]) {
      const reference = { x, y: 80, width: 96, height: 32 }
      const floating = { x: 0, y: 0, width: 100, height: 28 }
      const platform = {
        getElementRects: () => ({ reference, floating }),
        getClippingRect: () => ({ x: 0, y: 0, width: 200, height: 160 }),
        getDimensions: () => ({ width: 8.46875, height: 8.46875 }),
        getOffsetParent: () => ({ clientWidth: 98, clientHeight: 26 }),
        getScale: () => ({ x: 1, y: 1 }),
        isElement: () => true,
        isRTL: () => false
      }
      const r = await computePosition({}, {}, {
        placement: 'top', platform,
        middleware: [offset(10), shift(), arrow({ element: {}, padding: 8 })]
      })
      assert.equal(r.y, 42)
      assert.equal(r.x, Math.max(0, Math.min(100, x - 2)))
      const snapped = Math.round(r.x * scale) / scale
      cases.push({ scale, anchor: x, origin: r.x, snapped, local: r.middlewareData.arrow.x })
    }
  }
  // The two cases have the same snapped origin but distinct arrow positions.
  assert.equal(cases[2].snapped, cases[4].snapped)
  assert.equal(cases[4].local - cases[2].local, 0.25)
  console.log(JSON.stringify(cases))
}
measure().catch(error => { console.error(error); process.exitCode = 1 })
