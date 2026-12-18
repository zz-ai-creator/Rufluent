const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['menu-button.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/menu-button'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:280,height:440},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const key=scheme+'-'+scale
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('button').evaluateAll(nodes=>nodes.map(el=>{
        function box(node){
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const style=getComputedStyle(el)
        return {label:el.innerText,box:box(el),arrow:box(el.querySelector('.fui-MenuButton__menuIcon')),
          fill:style.backgroundColor,stroke:style.borderTopColor,ink:style.color,
          expanded:el.getAttribute('aria-expanded')==='true',disabled:el.disabled}
      }))
      assert.equal(rows.length,10)
      const glyph=await page.locator('svg').first().evaluate(el=>el.outerHTML)
      const trace=[]
      for(const input of ['Tab','Enter','ArrowDown','Enter','Space','Escape','Tab']){
        await page.keyboard.press(input)
        await require('./stable.cjs').settle(page)
        trace.push(await page.evaluate(key=>({key,focus:document.activeElement.innerText,
          expanded:document.querySelector('button').getAttribute('aria-expanded')==='true',
          commands:window.commands.slice()}),input))
      }
      assert.deepEqual(trace.at(-1).commands,['Save'])
      await page.close()
      const slots=await browser.newPage({viewport:{width:280,height:280},deviceScaleFactor:scale})
      await slots.setContent('<body style="margin:0"><main></main></body>')
      await slots.evaluate(v=>{window.scheme=v;window.slotCases=true},scheme)
      await slots.addScriptTag({content:code})
      await slots.waitForSelector('button')
      const slotHashes=await capture(slots,root+'/'+key+'-slots.png')
      const slotRows=await slots.locator('button').evaluateAll(nodes=>nodes.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        return {name:el.getAttribute('aria-label')||el.innerText,text:el.innerText,box:{x,y,width,height},
          icon:!!el.querySelector('.fui-Button__icon'),arrow:!!el.querySelector('.fui-MenuButton__menuIcon')}
      }))
      assert.equal(slotRows.length,6)
      report.cases[key]={hashes,rows,glyph,trace,slotRows,slotHashes}
      await slots.close()
    }
    fs.writeFileSync('../../target/menu-button/menu-button-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
