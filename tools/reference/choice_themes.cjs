const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['choice_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/choice-themes-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:960,height:288},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[data-row="Standalone"]')
      await settle(page)
      const states=[]
      let actions=[]
      async function record(name){
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png')
        const rows=await page.locator('[data-row]').evaluateAll(rows=>rows.map(row=>{
          const box=node=>{
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          return [...row.querySelectorAll('input')].map(input=>{
            const root=input.parentElement
            const indicator=root.querySelector('[class*="__indicator"]')
            const caption=input.labels[0]
            const css=getComputedStyle(indicator)
            return {role:root.classList[0].slice(4),label:caption.firstChild.textContent,
              root:box(root),input:box(input),indicator:box(indicator),caption:box(caption),
              checked:input.indeterminate?'mixed':input.checked,disabled:input.disabled,
              focused:document.activeElement===input,required:input.required,
              fill:css.backgroundColor,stroke:css.borderTopColor,mark:css.color,ink:getComputedStyle(caption).color}
          })
        }))
        assert.deepEqual(rows.map(row=>row.length),[8,8,8,8])
        for(const row of rows) assert(row[7].root.x+row[7].root.width<=956)
        states.push({name,hashes,rows,actions})
        actions=[]
      }
      async function move(point){
        await page.mouse.move(...point)
        actions.push({pointerMove:point})
      }
      async function press(point){
        await page.mouse.down()
        actions.push({pointerDown:point})
      }
      async function release(point){
        await page.mouse.up()
        actions.push({pointerUp:point})
      }
      const center=box=>[Math.round(box.x+box.width/2),Math.round(box.y+box.height/2)]
      const away=[948,201]
      await record('rest')
      await page.keyboard.press('Tab')
      actions.push({key:'Tab'})
      await record('focus')
      assert(states[1].rows[0][0].focused)
      for(const index of [0,1,2,3,6,7]){
        const control=states[0].rows[0][index]
        const point=center(control.indicator)
        await move(point)
        await record('hover'+index)
        if(!control.disabled){
          await press(point)
          await record('press'+index)
          await move(away)
          await release(away)
        }
      }
      for(const index of [2,3]){
        await move(center(states[0].rows[0][index].caption))
        await record('caption'+index)
      }
      const button=center(await page.getByRole('button',{name:'Change palette'}).boundingBox())
      for(const name of ['standard','restore']){
        await move(button)
        await press(button)
        await release(button)
        await move(away)
        await record(name)
      }
      assert.deepEqual(states.at(-1).rows,states[0].rows)
      assert.equal(states.at(-2).rows[0][0].fill,states.at(-2).rows[2][0].fill)
      assert.notEqual(states.at(-2).rows[1][0].fill,states[0].rows[1][0].fill)
      assert.notEqual(states[0].rows[0][0].fill,states[0].rows[2][0].fill)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
