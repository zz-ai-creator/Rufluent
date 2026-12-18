const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['toggle.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/toggle-web'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:240,height:600},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ToggleButton')
      const snapshots=[]
      async function snapshot(action,point=null){
        const hashes=await capture(page,root+'/'+key+'-'+snapshots.length+'.png')
        const rows=await page.getByRole('button').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const {color,backgroundColor,borderTopWidth}=getComputedStyle(el)
          return {label:el.ariaLabel||el.textContent,box:{x,y,width,height},color,backgroundColor,borderTopWidth,
            checked:el.getAttribute('aria-pressed')==='true',focus:document.activeElement===el,
            disabled:el.disabled||el.getAttribute('aria-disabled')==='true'}
        }))
        assert.equal(rows.length,13)
        snapshots.push({action,point,hashes,rows,events:await page.evaluate(()=>window.activations.slice())})
      }
      await snapshot('rest')
      for(const action of ['Tab','SpaceDown','SpaceUp','Enter','Tab','Enter','Tab','Space','Tab','Enter','Tab','Space','Shift+Tab']){
        if(action==='SpaceDown')await page.keyboard.down('Space')
        else if(action==='SpaceUp')await page.keyboard.up('Space')
        else await page.keyboard.press(action)
        await snapshot(action)
      }
      assert.deepEqual(snapshots.at(-1).events,[['Save',false],['Save',true],['Local',true],['Pin',false],['Fixed',false]])
      assert.equal(snapshots.at(-1).rows[5].checked,false)
      assert.equal(snapshots.at(-1).rows[4].focus,true)
      await page.keyboard.down('Space')
      await page.keyboard.press('Tab')
      await page.keyboard.up('Space')
      await snapshot('cancel')
      assert.deepEqual(snapshots.at(-1).events,snapshots.at(-2).events)
      for(const name of ['Save','Locked','Pending','Outline','More']){
        const row=snapshots.at(-1).rows.find(r=>r.label===name)
        const point=[row.box.x+row.box.width/2,row.box.y+row.box.height/2]
        await page.mouse.move(...point)
        await snapshot('pointerMove',point)
        await page.mouse.down()
        await snapshot('pointerDown',point)
        await page.mouse.up()
        await snapshot('pointerUp',point)
      }
      assert.deepEqual(snapshots.at(-1).events.slice(5),[['Save',false],['Outline',true],['More',false]])
      report.cases[key]=snapshots
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
