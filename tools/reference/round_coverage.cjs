// Sample the entire one-pixel exterior of CSS circles at all four integer phases.
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')

const radii=['10000px','9999px','999px','100px','50%']
const controls=['direct','gradient','split','inset','translucent','bleed']
const cell=76
const sizes=Array.from({length:64},(_,i)=>4+i)
function markup(radius,mode){
  let html=`<!doctype html><style>
    body{margin:0;background:black}
    div{position:absolute;overflow:hidden;border-radius:${radius}}
    i,b{position:absolute;inset:0;background:white}
    b{display:none}
    .direct{background:white}
    .direct i{display:none}
    .gradient i{background:linear-gradient(white,white)}
    .split i{right:50%}
    .split b{display:block;left:50%}
    .inset i{bottom:1px}
    .translucent i{opacity:.999}
    .bleed i{inset:-3px}
  </style>`
  for(const [index,size] of sizes.entries()){
    for(let phase=0;phase<4;phase++){
      const x=cell*(index%16)+4+(phase&1)
      const y=cell*(Math.floor(index/16)+4*phase)+4+(phase>>1)
      html+=`<div class="${mode}" style="left:${x}px;top:${y}px;width:${size}px;height:${size}px"><i></i><b></b></div>`
    }
  }
  return html
}
async function run(){
  const root=fs.mkdtempSync('../../target/rust/round-coverage-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:[
    '--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw'
  ]})
  try{
    const samples=[]
    for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,deviceScaleFactor:scale,
        viewport:{width:16*cell,height:16*cell}})
      for(const [radius,mode] of [...radii.map(r=>[r,'solid']),...controls.map(m=>[radii[0],m])]){
        await page.setContent(markup(radius,mode))
        const file=`${scale}-${mode}-${radii.indexOf(radius)}.png`
        const hashes=await capture(page,root+'/'+file)
        samples.push({scale,mode,radius,file,hashes})
      }
      await page.close()
    }
    fs.writeFileSync(root+'/meta.json',JSON.stringify({browser:browser.version(),cell,sizes,samples},null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
