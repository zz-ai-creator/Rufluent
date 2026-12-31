const run=require('./spacing.cjs')
function inspect(){
  const rows=[]
  function record(el,name){
    const {x,y,width,height}=el.getBoundingClientRect()
    if(!width||!height||x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error(name)
    rows.push({name,box:[x,y,width,height],direction:getComputedStyle(el).direction})
  }
  for(const el of document.querySelectorAll('.fui-Checkbox,.fui-Radio,.fui-Switch')){
    const label=el.querySelector('label')
    const name=label.textContent.replace(/\*$/,'')
    const input=el.querySelector('input')
    record(el,name)
    rows.at(-1).checked=input.indeterminate?'mixed':input.checked
    record(input,name+'-input')
    record(el.querySelector('.fui-Checkbox__indicator,.fui-Radio__indicator,.fui-Switch__indicator'),name+'-indicator')
    record(label,name+'-label')
  }
  return rows
}
const names=['Mail','Reports','Shared','Flags','Draft','Published','Sync','Backups','Compact','Alerts','Online','Offline']
  .flatMap(n=>[n,n+'-input',n+'-indicator',n+'-label'])
run({entry:'choice_spacing.jsx',prefix:'choice-spacing',viewport:{width:692,height:480},
  ready:'.fui-Switch',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
