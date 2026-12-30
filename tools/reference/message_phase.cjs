// Diagnostic only. Keep browser phase samples separate from component thresholds.
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')

async function run(){
  const root=fs.mkdtempSync('../../target/rust/message-phase-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const records=[]
  try{
    for(const scale of [1,2]) for(const text of [false,true]){
      const page=await browser.newPage({offline:true,viewport:{width:680,height:440},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="background:black;margin:0"></body>')
      await page.evaluate(({text,scale})=>{
        for(let j=0;j<10;j++) for(let i=0;i<=20;i++){
          const el=document.createElement('div')
          Object.assign(el.style,{
            position:'absolute',left:(32*i+2)+'px',top:(44*j+2)+'px',
            width:'28px',height:'36px',boxSizing:'border-box',
            background:j>=6?'#666':'white',opacity:j%2?'.4':'1',
            willChange:j>=8?'auto':'transform,opacity',
            transform:'translateY('+i/(20*scale)+'px)'
          })
          if(j>=2)el.style.borderRadius='4px'
          if(j>=4)el.style.border='1px solid white'
          if(text)el.textContent='x'
          document.body.appendChild(el)
        }
      },{scale,text})
      const shot=scale+'-'+(text?'text':'empty')+'.png'
      const hashes=await capture(page,root+'/'+shot)
      records.push({scale,text,shot,hashes})
      await page.close()
    }
    fs.writeFileSync(root+'/index.json',JSON.stringify({browser:browser.version(),records},null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
