const assert = require('node:assert/strict')
const fs = require('node:fs')

// Optional Chrome diagnostic for the six single-line persisted menu choices.
module.exports = async function traceMenu(page, prefix) {
  const client = await page.context().newCDPSession(page)
  const states = []
  let layers = []
  client.on('LayerTree.layerTreeDidChange', event => { layers = event.layers || [] })
  await client.send('LayerTree.enable')
  await client.send('Tracing.start', {
    transferMode: 'ReturnAsStream',
    categories: 'blink.user_timing,cc,disabled-by-default-cc.debug,disabled-by-default-devtools.timeline.layers'
  })
  return {
    async record(name) {
      const rows = await page.evaluate(() => Array.from(document.querySelectorAll('[role^=menuitem]'), el => {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
        const range = document.createRange()
        range.selectNodeContents(walker.nextNode())
        return {label: el.innerText, box: range.getBoundingClientRect().toJSON()}
      }))
      if (!rows.length) return
      assert.equal(rows.length, 6)
      const chunks = []
      const viewport = page.viewportSize()
      for (const layer of layers.filter(l => l.drawsContent && l.width && l.width < viewport.width)) {
        const {layerId} = layer
        const {snapshotId} = await client.send('LayerTree.makeSnapshot', {layerId})
        try {
          const {commandLog} = await client.send('LayerTree.snapshotCommandLog', {snapshotId})
          const baselines = commandLog.filter(c => c.method === 'drawTextBlob').map(c => c.params.y)
          if (!baselines.length) continue
          const {compositingReasonIds} = await client.send('LayerTree.compositingReasons', {layerId})
          chunks.push({layerId, width: layer.width, height: layer.height, baselines, compositingReasonIds})
        } finally {
          await client.send('LayerTree.releaseSnapshot', {snapshotId})
        }
      }
      await page.evaluate(n => performance.mark('menu-captured-' + n), name)
      states.push({name, rows, chunks})
    },
    async finish() {
      const done = new Promise(resolve => client.once('Tracing.tracingComplete', resolve))
      await client.send('Tracing.end')
      const {stream, dataLossOccurred} = await done
      assert(!dataLossOccurred)
      const parts = []
      try {
        while (true) {
          const {data, eof, base64Encoded} = await client.send('IO.read', {handle: stream})
          parts.push(Buffer.from(data, base64Encoded ? 'base64' : 'utf8'))
          if (eof) break
        }
      } finally {
        await client.send('IO.close', {handle: stream})
      }
      const trace = Buffer.concat(parts)
      fs.writeFileSync(prefix + '.trace.json', trace)
      fs.writeFileSync(prefix + '.layers.json', JSON.stringify(states, null, 2))
    }
  }
}
