const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['button_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/button-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:560,height:152},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ToggleButton')
      const states = []
      async function snapshot(name){
        await settle(page)
        const rows = await page.evaluate(()=>Array.from(document.querySelectorAll('button'), node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          const {x:gx,y:gy}=node.querySelector('svg').getBoundingClientRect()
          const css=getComputedStyle(node)
          return {name:node.textContent,box:[x,y,width,height],icon:[gx+10,gy+10],
            color:css.color,background:css.backgroundColor,iconColor:getComputedStyle(node.querySelector('svg')).color}
        }))
        assert.equal(rows.length,15)
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
        states.push({name,rows,hashes})
      }
      await snapshot('rest')
      for(const item of states[0].rows.slice(0,10)){
        const [x,y,w,h]=item.box
        await page.mouse.move(x+w/2,y+h/2)
        await snapshot(item.name+'-hover')
        await page.mouse.down()
        await snapshot(item.name+'-press')
        await page.mouse.up()
      }
      await page.mouse.move(1,1)
      await snapshot('end')
      assert.deepEqual(states[0].hashes,states.at(-1).hashes)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
