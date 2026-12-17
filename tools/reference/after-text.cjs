const fs=require('node:fs')
const {chromium}=require('playwright-core')
async function run(){
  const root='../../.local/m10/after-text'
  fs.mkdirSync(root,{recursive:true})
  const source=fs.readFileSync('../../examples/probes/AfterText.ruvue','utf8')
  const style=source.split('<style scoped>')[1].split('</style>')[0]
  const markup=source.split('<window width="144px" height="160px">')[1].split('</window>')[0].replace(/<(\/?)text\b/g,'<$1span')
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const report={browser:browser.version(),cases:{},frames:{}}
    for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:144,height:160},deviceScaleFactor:scale})
      await page.setContent('<style>body{margin:0}div{display:flex;box-sizing:border-box}'+style+'</style>'+markup)
      report.frames[scale]=await require('./stable.cjs').capture(page,root+'/row-'+scale+'.png')
      report.cases[scale]=await page.locator('span').evaluateAll(items=>items.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        return {text:el.textContent,x,y,width,height}
      }))
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
