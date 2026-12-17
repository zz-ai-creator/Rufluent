const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
async function run(){
  const root='../../.local/m10/check-stroke'
  fs.mkdirSync(root,{recursive:true})
  const source=fs.readFileSync('../../examples/probes/CheckStroke.ruvue','utf8')
  const style=source.split('<style scoped>')[1].split('</style>')[0]
  const body=source.split('<Window width="80px" height="48px">')[1].split('</Window>')[0]
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const report={browser:browser.version(),frames:{}}
    for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:80,height:48},deviceScaleFactor:scale})
      await page.setContent('<style>*{margin:0;box-sizing:border-box}div{display:flex}'+style+'</style>'+body)
      report.frames[scale]=await capture(page,root+'/web-'+scale+'.png')
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
