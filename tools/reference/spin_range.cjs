// Browser-only control. Preserve the raw CDP type and property presence.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {settle} = require('./stable.cjs')

async function run() {
  const out = fs.mkdtempSync('../../target/rust/spin-range-')
  console.log(out)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    let baseline
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true, colorScheme:theme, deviceScaleFactor:scale})
      await page.setContent('<!doctype html><button>Done</button><main></main>')
      const configs = []
      for (const [min,max] of [[null,null],[3,7],[-7,-3],[-1,1],[3,null],[null,-3],[0.1,0.3]]) {
        for (const raw of [null,'',' ','abc','0','0.2','-9','9','4.25','2e-1','0.1','2.01','0.3','3.14','4.9999','0.01']) {
          configs.push({min,max,raw,label:'Quantity '+configs.length})
        }
      }
      await page.evaluate(configs => {
        for (const {min,max,raw,label} of configs) {
          const el = document.createElement('input')
          el.role = 'spinbutton'
          el.ariaLabel = label
          el.ariaValueMin = min
          el.ariaValueMax = max
          el.ariaValueNow = raw
          el.value = 'Pending'
          document.querySelector('main').append(el)
        }
      }, configs)
      const cdp = await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const rows = []
      for (const pass of ['initial','mutated','restored']) {
        await page.evaluate(({pass,configs}) => {
          document.querySelectorAll('input').forEach((el,i) => {
            if (pass === 'mutated') el.ariaValueNow = '5'
            if (pass === 'restored') el.ariaValueNow = configs[i].raw
          })
        },{pass,configs})
        await settle(page)
        const dom = await page.locator('input').evaluateAll(nodes => nodes.map(el => el.getAttribute('aria-valuenow')))
        const {nodes} = await cdp.send('Accessibility.getFullAXTree')
        const spins = nodes.filter(n => n.role?.value === 'spinbutton')
        assert.equal(spins.length,configs.length)
        const sample = configs.map((config,i) => {
          const node = spins.find(n => n.name?.value === config.label)
          assert.ok(node)
          const raw = pass === 'mutated' ? '5' : config.raw
          assert.equal(dom[i],raw)
          const properties = Object.fromEntries(node.properties.filter(p => ['valuemin','valuemax','valuetext'].includes(p.name)).map(p => [p.name,p.value]))
          return {...config,raw,ax:node.value ?? null,properties}
        })
        rows.push(sample)
      }
      fs.writeFileSync(out+'/'+theme+'-'+scale+'.json', JSON.stringify({browser:browser.version(),rows},null,2))
      assert.deepEqual(rows[0],rows[2])
      if (baseline) assert.deepEqual(rows,baseline)
      baseline = rows
      await page.close()
    }
    console.log(baseline.length,baseline[0].length)
  } finally {
    await browser.close()
  }
}
run().catch(error => {console.error(error);process.exitCode=1})
