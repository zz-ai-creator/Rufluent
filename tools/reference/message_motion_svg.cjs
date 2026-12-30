// Keep the same fractional offset and compare four transforms to layout positioning.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['messages.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/message-svg-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,viewport:{width:640,height:360},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(theme=>window.dark=theme==='dark',theme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-MessageBar')
      await settle(page)
      const records=[]
      for(const mode of ['path','svg','row','layout','layer']){
        const metrics=await page.evaluate(mode=>{
          const row=[...document.querySelectorAll('.fui-MessageBar')].find(el=>el.textContent.includes('Offline'))
          const svg=row.querySelector('svg')
          const path=svg.querySelector('path')
          const height=row.offsetHeight
          // At 100 ms in the linear 250 ms entrance, 60% of the row is still above the destination.
          const offset=-.6*height,top=Math.floor(offset),part=offset-top
          Object.assign(row.style,{opacity:'.4',transform:'none',position:'relative',top:top+'px',willChange:'auto'})
          svg.style.transform='none'
          path.removeAttribute('transform')
          const move='translateY('+part+'px)'
          if(mode==='path')path.setAttribute('transform','translate(0 '+part+')')
          if(mode==='svg')svg.style.transform=move
          if(mode==='row')row.style.transform=move
          if(mode==='layout')row.style.top=offset+'px'
          if(mode==='layer')Object.assign(row.style,{transform:move,willChange:'transform, opacity'})
          return {height,offset,svgWidth:svg.getBoundingClientRect().width,viewWidth:svg.viewBox.baseVal.width}
        },mode)
        assert.equal(metrics.svgWidth,metrics.viewWidth)
        const shot=theme+scale+mode+'.png'
        const frames=await capture(page,root+'/'+shot)
        records.push({mode,metrics,shot,frames})
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),records},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
