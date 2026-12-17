const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
async function run(){
  const root='../../.local/m10/curved-stroke'
  fs.mkdirSync(root,{recursive:true})
  const style=fs.readFileSync('../../examples/probes/CurvedStroke.ruvue','utf8').split('<style scoped>')[1].split('</style>')[0]
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:80,height:48},deviceScaleFactor:2})
    await page.setContent('<style>*{margin:0;box-sizing:border-box;border-style:solid;border-width:0}.canvas{display:flex}'+style+'</style><div class="canvas"><div class="circle"></div><div class="circle muted"></div></div>')
    const hashes=await capture(page,root+'/web.png')
    fs.writeFileSync(root+'/reference.json',JSON.stringify({browser:browser.version(),hashes}))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
