const run=require('./spacing.cjs')
function inspect(){
  const rows=[]
  function record(el,name){
    const {x,y,width,height}=el.getBoundingClientRect()
    if(!width||!height||x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error(name)
    rows.push({name,box:[x,y,width,height],direction:getComputedStyle(el).direction})
  }
  const names=['list','tree','person','table-check','table-radio','grid-check','grid-radio']
  const texts=['Amber','Draft','Ada','Notes','Invoices','Tasks','Tasks']
  for(const [i,el] of [...document.querySelectorAll('.fui-Checkbox,.fui-Radio')].entries()){
    const row=el.closest('.fui-ListItem,.fui-TreeItem,.fui-TableRow,.fui-DataGridRow')
    const input=el.querySelector('input')
    if(!row||row.textContent.trim()!==texts[i]||input.checked||input.indeterminate||
      input.type!==([2,4,6].includes(i)?'radio':'checkbox'))throw Error(names[i]+' '+row?.textContent)
    record(row,names[i])
    record(el,names[i]+'-root')
    record(input,names[i]+'-input')
    record(el.querySelector('.fui-Checkbox__indicator,.fui-Radio__indicator'),names[i]+'-indicator')
    if(i>=3){
      record(el.closest('.fui-TableSelectionCell,.fui-DataGridSelectionCell'),names[i]+'-selection')
      record(row.querySelector('.fui-TableCell,.fui-DataGridCell'),names[i]+'-content')
    }
  }
  return rows
}
const names=['list','tree','person','table-check','table-radio','grid-check','grid-radio']
  .flatMap((n,i)=>[n,n+'-root',n+'-input',n+'-indicator',...(i>=3?[n+'-selection',n+'-content']:[])])
run({entry:'selection_spacing.jsx',prefix:'selection-spacing',viewport:{width:420,height:480},
  ready:'.fui-DataGridRow',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
