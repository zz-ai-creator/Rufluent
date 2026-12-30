const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const script=require('esbuild').buildSync({entryPoints:['overlay_type.jsx'],bundle:true,write:false}).outputFiles[0].text
const panels=['MenuPopover','PopoverSurface','Tooltip__content','DialogSurface','OverlayDrawer']
const labels=['Menu','Status','Save','Dialog','Drawer']
async function run(){
  const root=fs.mkdtempSync('../../target/rust/overlay-type-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,viewport:{width:680,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      for(let i=-1;i<10;i++){
        const kind=i<0?'Counts':panels[i%5]
        const key=[theme,scale,kind,+(i>=5)].join('-')
        await page.goto('about:blank')
        await page.mouse.move(8,8)
        await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
        await page.evaluate(v=>window.dark=v,theme==='dark')
        await page.addScriptTag({content:script})
        await page.waitForSelector('.fui-MenuButton',{timeout:4000})
        await settle(page)
        let point=null
        if(i>=0){
          const button=page.locator('button').filter({hasText:new RegExp('^'+labels[i%5]+'$')}).nth(+(i>=5))
          const b=await button.boundingBox({timeout:3000})
          point=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)]
          if(kind==='Tooltip__content')await page.mouse.move(...point)
          else {await page.mouse.click(...point);await page.mouse.move(8,8)}
          await page.waitForSelector('.fui-'+kind+':visible',{timeout:4000})
          await settle(page)
        }
        const rows=await page.evaluate(kind=>{
          const targets=kind==='Counts'?[...document.querySelectorAll('.fui-AvatarGroup button')]:
            [...document.querySelectorAll('.fui-'+kind)].filter(n=>n.checkVisibility({visibilityProperty:true}) && n.getClientRects().length)
          return targets.map(n=>{
            const {x,y,width,height}=n.getBoundingClientRect()
            const {fontFamily,fontSize,fontWeight,lineHeight}=getComputedStyle(n)
            return {x,y,width,height,fontFamily,fontSize,fontWeight,lineHeight,label:n.textContent.trim()}
          })
        },kind)
        if(rows.length!==(i<0?12:1))throw Error(key+' missing targets')
        const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,point,kind,hashes}))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
