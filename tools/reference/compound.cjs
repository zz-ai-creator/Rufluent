const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {buttonHistory}=require('./button_history.cjs')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['compound.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/compound-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({offline:true,viewport:{width:320,height:840},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const buttons=page.locator('button')
      const names=['Create New file','Send By email','Disabled No access','Review Read only','Save Draft','Share Copy link','Open Folder','Close Window','Reset','Publish now']
      for(const name of names)assert.equal(await page.getByRole('button',{name,exact:true}).count(),1,name)
      async function record(name){
        const history=status?await buttonHistory(page,''):undefined
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await buttons.evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const detail=el.querySelector('.fui-CompoundButton__secondaryContent')
          const content=el.querySelector('.fui-CompoundButton__contentContainer')
          function font(node,text){
            const css=getComputedStyle(node)
            return {text,fontSize:parseFloat(css.fontSize),fontWeight:Number(css.fontWeight),
              lineHeight:parseFloat(css.lineHeight)}
          }
          const fonts=[font(content,content.firstChild.textContent)]
          if(detail)fonts.push(font(detail,detail.textContent))
          return {x,y,width,height,fonts,focus:el===document.activeElement,disabled:el.disabled,
            ariaDisabled:el.getAttribute('aria-disabled'),color:getComputedStyle(el).color,
            secondary:detail&&getComputedStyle(detail).color}
        }))
        states[name]={frames,rows,history,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      await page.keyboard.press('Tab')
      await record('focus')
      await page.keyboard.press('Space')
      await page.keyboard.press('Tab')
      await record('primary')
      await page.keyboard.press('Enter')
      await page.keyboard.press('Tab')
      await record('locked')
      await page.keyboard.press('Space')
      await page.keyboard.press('Enter')
      await page.keyboard.press('Tab')
      await record('next')
      for(const i of [0,1,2,3,5,6,9]){
        const r=states.rest.rows[i]
        await page.mouse.move(Math.round(r.x+r.width/2),Math.round(r.y+r.height/2))
        await record('hover'+i)
        await page.mouse.down()
        await record('press'+i)
        await page.mouse.up()
      }
      await record('end')
      assert.deepEqual(states.end.events,[0,1,0,1,5,6,9])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,names,states,browser:browser.version()},null,2))
      console.log(key,states.rest.rows.map(r=>[r.width,r.height]))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
