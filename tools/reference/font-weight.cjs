const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
async function run() {
  const root = '../../.local/m10/font-weight'
  fs.mkdirSync(root,{recursive:true})
  const source = fs.readFileSync('../../examples/probes/FontWeight.ruvue','utf8')
  const css = source.match(/<style scoped>([\s\S]*?)<\/style>/)[1]
  const markup = source.match(/<div[\s\S]*?<\/div>/)[0].replace(/<(\/?)text\b/g,'<$1span').replaceAll('{{ sample }}',JSON.parse(source.match(/const sample = ref\((.*)\)/)[1]))
  const browser = await chromium.launch({channel:'chrome',headless:true})
  const result = {browser:browser.version(), cases:{}}
  try {
    for (const scale of [1,2]) {
      const page = await browser.newPage({viewport:{width:240,height:120},deviceScaleFactor:scale})
      await page.setContent('<style>body{margin:0}.column{display:flex}'+css+'</style>'+markup)
      const hashes = await capture(page,root+'/'+scale+'.png')
      const rows = await page.locator('span').evaluateAll(nodes=>nodes.map(el=>{
        const {width,height,y} = el.getBoundingClientRect()
        return {weight:Number(getComputedStyle(el).fontWeight),width,height,y}
      }))
      result.cases[scale] = {hashes,rows}
      await page.close()
    }
    fs.writeFileSync('../../catalog/font-weight-browser.json',JSON.stringify(result,null,2)+'\n')
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error);process.exitCode=1})
