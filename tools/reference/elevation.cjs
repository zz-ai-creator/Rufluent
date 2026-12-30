const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['elevation.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/elevation-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:576,height:352},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      const tile = fs.readFileSync('../../examples/themes/src/tile.svg').toString('base64')
      await page.evaluate(data=>window.tile='data:image/svg+xml;base64,'+data,tile)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Toast')
      const states = []
      async function snapshot(name){
        await settle(page)
        const rows = await page.evaluate(()=>{
          const parts = {Apply:'button.fui-Button', Overview:'.fui-Tab', Notes:'.fui-Tab',
            Document:'.fui-Card', Locked:'.fui-Card', Tile:'.fui-Image', Notice:'.fui-Toast',
            City:'.fui-Dropdown', Actions:'.fui-MenuButton', List:'.fui-Listbox', Panel:'.fui-MenuPopover'}
          const rows = []
          for(const [name,selector] of Object.entries(parts)){
            const node = [...document.querySelectorAll(selector)].find(e=>
              ['Apply','Overview','Notes','Document','Locked'].includes(name)?e.textContent.startsWith(name):true)
            if(!node)continue
            const {x,y,width,height}=node.getBoundingClientRect()
            rows.push({name,box:[x,y,width,height],shadow:getComputedStyle(node).boxShadow,
              focus:node===document.activeElement})
          }
          return rows
        })
        const popup = ['List','Panel'].includes(name)
        assert.equal(rows.length,popup?10:9,JSON.stringify(rows))
        if(popup)assert.equal(rows.at(-1).name,name)
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
        states.push({name,rows,hashes})
      }
      await snapshot('custom')
      await page.keyboard.press('Tab')
      for(const name of ['Apply','Overview','Notes']){
        await page.keyboard.press('Tab')
        await snapshot(name)
        assert.deepEqual(states.at(-1).rows.filter(row=>row.focus).map(row=>row.name),[name])
      }
      for(const [target,name] of [['Document','hover'],['City','List'],['Actions','Panel']]){
        const [x,y,w,h] = states[0].rows.find(item=>item.name===target).box
        await page.mouse.move(x+w/2,y+h/2)
        if(name!=='hover')await page.mouse.click(x+w/2,y+h/2)
        await snapshot(name)
        if(name!=='hover')await page.keyboard.press('Escape')
      }
      for(const name of ['standard','restore']){
        await page.mouse.click(48,32)
        await page.mouse.move(1,1)
        await snapshot(name)
      }
      assert.deepEqual(states[0].hashes,states.at(-1).hashes)
      assert.notDeepEqual(states[0].hashes,states.at(-2).hashes)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
