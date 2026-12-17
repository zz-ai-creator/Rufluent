const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
async function run(){
  const root='../../.local/m10/round-fill'
  fs.mkdirSync(root,{recursive:true})
  const source=fs.readFileSync('../../examples/probes/RoundFill.ruvue','utf8')
  const style=source.split('<style scoped>')[1].split('</style>')[0]
  const body=source.split('<window width="128px" height="128px">')[1].split('</window>')[0].replaceAll('/>','></div>').replace(/<(\/?)text\b/g,'<$1span')
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const report={browser:browser.version(),frames:{},bounds:{}}
    for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:128,height:128},deviceScaleFactor:scale})
      await page.setContent('<style>*{margin:0;box-sizing:border-box;border:0 solid}div{display:flex}'+style+'</style>'+body)
      report.frames[scale]=await capture(page,root+'/web-'+scale+'.png')
      report.bounds[scale]=await page.locator('.labeled .disk').evaluateAll(nodes=>nodes.map(el=>el.getBoundingClientRect().toJSON()))
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
