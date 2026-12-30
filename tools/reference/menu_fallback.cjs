// Run the positioning middleware on measured rectangles, without starting a browser.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {createHash} = require('node:crypto')
const {computePosition, detectOverflow} = require('@floating-ui/core')
const {getSide, getAlignmentSides} = require('@floating-ui/utils')
const middleware = path.join(path.dirname(require.resolve('@fluentui/react-positioning')), 'middleware')
const {flip} = require(path.join(middleware, 'flip.cjs'))
const {shift} = require(path.join(middleware, 'shift.cjs'))

// The primary side is after-top. Keep the order from Fluent's useMenu.
const fallbackPositions = ['after', 'after-bottom', 'before-top', 'before', 'before-bottom', 'above']
const variants = {default:{}, cover:{shiftToCoverTarget:true}, free:{disableTether:'all'}}

async function place(rtl, width, height, ref, variant = 'default') {
  const [x, y, w, h] = ref
  const log = []
  let before
  const platform = {
    getElementRects: () => ({
      reference:{x, y, width:w, height:h},
      floating:{x:0, y:0, width:300, height:110},
    }),
    isRTL: () => rtl,
    getClippingRect: () => ({x:0, y:0, width, height}),
    async detectOverflow(state, options) {
      const overflow = await detectOverflow(state, options)
      if (!before) {
        const {placement, rects, x, y} = state
        const sides = [getSide(placement), ...getAlignmentSides(placement, rects, rtl)]
        log.push({placement, x, y, sides, overflows:sides.map(side => overflow[side])})
      }
      return overflow
    },
  }
  const options = {isRtl:rtl, fallbackPositions, ...variants[variant]}
  const observe = {name:'beforeShift', fn(state) {
    before = [state.x, state.y]
    return {}
  }}
  const result = await computePosition({}, {}, {
    placement:rtl ? 'left-start' : 'right-start', platform,
    middleware:[flip(options), observe, shift(options)],
  })
  assert.equal(log.at(-1).placement, result.placement)
  return {rtl, width, height, ref, variant, log, placement:result.placement, before, after:[result.x, result.y]}
}

async function trace(reference) {
  const original = [], probes = [], outside = []
  for (const mode of [0, 1]) {
    const rtl = mode === 1
    for (const scale of [1, 2]) {
      const key = 'light-' + scale + '-' + mode
      const data = JSON.parse(fs.readFileSync(path.join(reference, key + '.json')))
      assert.equal(data.version, '9.75.0')
      assert.equal(data.dir, rtl ? 'rtl' : 'ltr')
      assert.equal(data.scale, scale)
      assert.equal(data.states.length, 9)
      for (const index of [1, 2, 3, 4, 5, 6]) {
        const state = data.states[index]
        const png = fs.readFileSync(path.join(reference, key + '-' + index + '.png'))
        assert.deepEqual(state.hashes, Array(5).fill(createHash('sha256').update(png).digest('hex')))
        const row = await place(rtl, state.width, data.viewport.height, state.items[0].box)
        assert.deepEqual([...row.after, 300, 110], state.panels[1].box)
        assert.equal(row.placement, state.placements[1])
        original.push({key, index, ...row})
      }
    }
    // Keep the trigger centered as in PopupChild. Vary only the clipping rectangle and anchor.
    const sizes = [[590,360,109], [683,360,109], [684,360,109], [685,360,109], [686,360,109],
      [770,360,109], [900,190,109], [900,100,52], [900,100,8], [900,100,67], [900,80,35], [900,60,20]]
    for (const [width, height, y] of sizes) {
      const buttonLeft = width / 2 - 48
      const x = buttonLeft + (rtl ? 96 - 138 : 0) + 5
      for (const variant of Object.keys(variants)) {
        probes.push(await place(rtl, width, height, [x,y,128,32], variant))
      }
    }
    for (const width of [100, 200]) {
      for (const x of [-135, -125, width + 7]) {
        for (const variant of Object.keys(variants)) {
          outside.push(await place(rtl, width, 360, [x,109,128,32], variant))
        }
      }
    }
  }
  return {original, probes, outside}
}

trace(process.argv[2]).then(data => console.log(JSON.stringify(data, null, 2))).catch(error => {
  console.error(error)
  process.exitCode = 1
})
