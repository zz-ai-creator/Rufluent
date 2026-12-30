// Measure each layer of the shared rotated popover edge on a black background.
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')

const variants={
  bordered:'border:1px solid transparent',
  padding:'padding:1px',
  single:'border-right:1px solid transparent',
  square:'border-radius:0',
  mask:'overflow:hidden;background:none',
  child:'overflow:hidden;background:none',
  triangle:'border:1px solid transparent;clip-path:polygon(0 0,100% 100%,0 100%)'
}
const rows=Array.from({length:64},(_,i)=>({width:10.5+i/64,angle:-45}))
for(const angle of [-45,135]){
  for(const width of [8.46875,11.296875,8,11]) rows.push({width,angle})
}
const cell=32
const columns=Object.keys(variants)
const styles=Object.entries(variants).map(([key,value])=>'.'+key+' > span{'+value+'}').join('\n')
const tiles=rows.map(({width,angle},row)=>columns.map((key,col)=>{
  const x=cell*(col+.5)-width/2
  const y=cell*(row+.5)-width/2
  return `<div class="${key}" style="left:${x}px;top:${y}px;width:${width}px;height:${width}px;transform:rotate(${angle}deg)"><span></span></div>`
}).join('')).join('\n')

async function run(){
  const root=fs.mkdtempSync('../../target/rust/arrow-layers-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:[
    '--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw'
  ]})
  try{
    const hashes={}
    for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,deviceScaleFactor:scale,
        viewport:{width:columns.length*cell,height:rows.length*cell}})
      await page.setContent(`<!doctype html><style>
        body{margin:0;background:black;will-change:transform}
        div{position:absolute}
        span{display:block;box-sizing:border-box;width:calc(100% + 2px);height:calc(100% + 2px);
             margin:-1px;background:white;border-bottom-left-radius:2px}
        ${styles}
        .child span::after,.mask span::after{display:block;content:"";width:100%;height:100%;background:white}
        .mask span::after{width:200%;height:200%;transform:translate(-25%,-25%)}
      </style>${tiles}`)
      hashes[scale]=await capture(page,root+'/'+scale+'.png')
      await page.close()
    }
    fs.writeFileSync(root+'/meta.json',JSON.stringify({browser:browser.version(),cell,rows,columns,hashes},null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
