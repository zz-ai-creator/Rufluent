const run=require('./spacing.cjs')
function inspect(){
  const rows=[]
  function record(el,name){
    const {x,y,width,height}=el.getBoundingClientRect()
    if(!width||!height||x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error(name)
    rows.push({name,box:[x,y,width,height],direction:getComputedStyle(el).direction})
  }
  for(const el of document.querySelectorAll('.fui-TagPickerControl')){
    const editor=el.querySelector('[role=combobox]')
    const name=editor.getAttribute('aria-label')
    if(editor.localName!==(name.endsWith('underline')?'button':'input'))throw Error(name)
    record(el,name)
    record(editor,name+'-editor')
    const arrow=el.querySelector('.fui-TagPickerControl__expandIcon')
    record(arrow,name+'-arrow')
    record(arrow.querySelector('svg'),name+'-icon')
    for(const tag of el.querySelectorAll('.fui-Tag'))record(tag,name+'-'+tag.textContent)
  }
  return rows
}
const names=['medium','large','extra-large'].flatMap(size=>['outline','underline','filled-lighter'].flatMap((a,i)=>
  ['','-editor','-arrow','-icon',...(i===2?['-Ada','-Ben']:[])].map(s=>size+' '+a+s)))
run({entry:'picker_spacing.jsx',prefix:'picker-spacing',viewport:{width:980,height:324},
  ready:'.fui-TagPickerButton',inspect,names,extraModes:['compact','compact-rtl']})
  .catch(error=>{console.error(error);process.exitCode=1})
