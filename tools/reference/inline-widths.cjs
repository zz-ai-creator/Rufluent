const fs=require('node:fs')
const {chromium}=require('playwright-core')
async function run(){
  const root='../../.local/m10/inline-widths'
  fs.mkdirSync(root,{recursive:true})
  const source=fs.readFileSync('../../examples/probes/InlineWidths.ruvue','utf8')
  const style=source.split('<style scoped>')[1].split('</style>')[0]
  const markup=source.match(/<div[\s\S]*?<\/div>/)[0].replace(/<(\/?)text\b/g,'<$1span').replace('{{ first }}',JSON.parse(source.match(/const first = ref\((.*)\)/)[1]))
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const report={browser:browser.version(),cases:{},frames:{}}
    for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:320,height:80},deviceScaleFactor:scale})
      await page.setContent('<style>body{margin:0}.row{display:flex}'+style+'</style>'+markup)
      report.frames[scale]=await require('./stable.cjs').capture(page,root+'/row-'+scale+'.png')
      report.cases[scale]=await page.locator('span').evaluateAll(items=>items.map(el=>{
        const {x,width}=el.getBoundingClientRect()
        return {text:el.textContent,x,width}
      }))
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
