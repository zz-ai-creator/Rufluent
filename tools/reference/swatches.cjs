const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['swatches.jsx'],bundle:true,write:false}).outputFiles[0].text
const grid=process.argv[2]==='--grid'
const brand=process.argv[2]==='--brand'
const media=brand||process.argv[2]==='--media'
const sizes=process.argv[2]==='--sizes'
const restore=process.argv[3]==='--restore-frame'
const restoreAt=restore && process.argv.length===5?Number(process.argv[4]):null
if(restore){
  assert.equal(process.argv[2],'--sizes')
  assert(process.argv.length===4 || (Number.isInteger(restoreAt) && restoreAt>=0 && restoreAt<22))
}
const sampleFrame=restore?require('./restore_frame.cjs'):capture
const fullRaster=sizes && process.argv[3]==='--full-raster-probe'
const repaint=sizes && process.argv[3]==='--repaint' ? Number(process.argv[4]) : null
if(repaint!==null)assert([4,5,6,10,17].includes(repaint))
const repaintKind=repaint===null?'both':process.argv[5]??'both'
const overrides={
  both:'background-color:magenta!important;border-radius:0!important',
  fill:'background-color:magenta!important',
  radius:'border-radius:0!important',
  outline:'outline:1px solid magenta!important',
  layer:'will-change:transform!important'
}
const targets={
  self:'.fui-ColorSwatch[aria-label="Mint large"]',
  neighbor:'.fui-ColorSwatch[aria-label="Blue large"]',
  remote:'.fui-ColorSwatch[aria-label="Blue extra-small"]',
  history:'#log'
}
const selector=targets[repaintKind]??'.fui-ColorSwatch'
assert(Object.hasOwn(overrides,repaintKind)||Object.hasOwn(targets,repaintKind))
assert.equal(process.argv.length,repaint!==null?(process.argv[5]?6:5):restore&&restoreAt!==null?5:fullRaster||restore?4:grid||media||sizes?3:2)
async function run(){
  const root=fs.mkdtempSync(restore?'../../target/rust/swatch-restore-':fullRaster?'../../target/rust/swatch-full-raster-probe-':repaint!==null?'../../target/rust/swatch-repaint-probe-':sizes?'../../target/rust/swatch-sizes-web-':media?'../../target/rust/swatch-media-web-':grid?'../../target/rust/swatch-grid-web-':'../../target/rust/swatches-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,...(fullRaster?{args:['--disable-partial-raster']}:{})})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.evaluate(value=>window.grid=value,grid)
      if(sizes)await page.evaluate(()=>window.sizes=true)
      if(media){
        if(brand)await page.evaluate(()=>window.brand=true)
        await page.route('https://fixtures.invalid/bands.svg',route=>route.fulfill({path:'../../examples/images/src/bands.svg',contentType:'image/svg+xml'}))
        await page.evaluate(()=>{window.media=true;const base=document.createElement('base');base.href='https://fixtures.invalid/';document.head.append(base)})
        await page.evaluate(async()=>{const image=new Image();image.src='./bands.svg';await image.decode()})
      }
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SwatchPicker')
      const cdp=await page.context().newCDPSession(page)
      const actions=sizes?["start","Tab","Tab","ArrowRight","Enter","Tab","ArrowRight","Space","Tab","Shift+Tab",[34,82],"down","up",[56,82],"down","up",[40,124],"down","up",[76,40],"down","up"]:media?["start","Tab","Tab","ArrowRight","Space","ArrowRight","Enter","ArrowLeft","ArrowLeft","Space","Tab","Shift+Tab",[69,86],"down","up",[102,86],"down","up",[76,40],"down","up"]:grid?["start","Tab","Tab","ArrowRight","ArrowDown","Space","ArrowRight","ArrowRight","ArrowUp","Enter","Home","End","ArrowLeft","Tab","Shift+Tab",[39,120],"down","up",[76,40],"down","up"]:["start","Tab","Tab","ArrowRight","ArrowRight","Space","ArrowLeft","Enter","Home","End","ArrowRight","Tab","ArrowDown","Space","Tab","Shift+Tab",[38,86],"down","up",[134,86],"down","up",[76,40],"down","up"]
      if(brand)actions.push([38,86],'down','up',[134,86],[76,40])
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await sampleFrame(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('.fui-SwatchPicker,.fui-SwatchPickerRow,.fui-ColorSwatch,.fui-ImageSwatch,.fui-EmptySwatch')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),color:css.backgroundColor,border:css.border,radius:css.borderRadius,shadow:css.boxShadow,svg:el.querySelector('svg')?.outerHTML}
          })
          return {boxes,action:index,history:document.querySelector('#log').textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['radiogroup','radio','button','grid','row','gridcell'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
        if(i===repaint){
          const read=()=>page.evaluate(()=>({
            focus:document.activeElement.outerHTML,
            log:document.querySelector('#log').textContent,
            items:[...document.querySelectorAll('.fui-ColorSwatch')].map(el=>{
              const s=getComputedStyle(el)
              return [el.outerHTML,el.getBoundingClientRect().toJSON(),s.backgroundColor,s.borderRadius,s.boxShadow]
            })
          }))
          const before=await read()
          states[i].repaintKind=repaintKind
          if(Object.hasOwn(targets,repaintKind))assert.equal(await page.locator(selector).count(),1)
          for(const [test,content] of [
            ['cover','body::after{content:"";position:fixed;inset:0;background:black;z-index:99999;pointer-events:none}'],
            ['repaint',selector+'{'+(overrides[repaintKind]??overrides.outline)+'}']
          ]){
            const style=await page.addStyleTag({content})
            await settle(page)
            await page.screenshot()
            await style.evaluate(el=>el.remove())
            await settle(page)
            states[i][test]=await capture(page,root+'/'+key+'-'+test+'.png',{store:root+'/frames',caret:'initial'})
            assert.deepEqual(await read(),before)
          }
          break
        }
      }
      const probe=restore?{probe:'restore-frame',restoreAt}:fullRaster?{probe:'disable-partial-raster'}:repaint!==null?{probe:'repaint'}:{}
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),...probe,...(brand?{brand:true}:{}),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
