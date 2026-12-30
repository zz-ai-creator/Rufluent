// Shared by images.cjs --fluent and sliders.cjs --fluent only.
const assert=require('node:assert/strict')

async function observe(page){
  await page.evaluate(()=>{
    window.fluent=true
    window.events=[]
    for(const type of ['focusin','focusout','click','keydown','keyup','pointerdown','pointerup']){
      document.addEventListener(type,e=>{
        const target=e.target
        window.events.push([type,target.getAttribute('aria-label')||target.textContent,e.key??null,e.detail,e.isTrusted])
      },true)
    }
  })
}

async function controls(page){
  return page.evaluate(()=>{
    const nodeInfo = el=>{
      const {x,y,width,height}=el.getBoundingClientRect()
      const s=getComputedStyle(el)
      return {text:el.textContent,x,y,width,height,focused:el===document.activeElement,
        focusVisible:el.matches(':focus-visible'),hover:el.matches(':hover'),element:el.tagName,
        font:s.font,color:s.color,background:s.backgroundColor,
        appearance:s.appearance,colorScheme:s.colorScheme,outline:s.outline,outlineOffset:s.outlineOffset,
        borderColor:s.borderColor,borderWidth:s.borderWidth,borderRadius:s.borderRadius,padding:s.padding,
        fontSize:s.fontSize,fontWeight:s.fontWeight,fontFamily:s.fontFamily,fontStyle:s.fontStyle,
        letterSpacing:s.letterSpacing,lineHeight:s.lineHeight,alignSelf:s.alignSelf,display:s.display,
        disabled:!!el.disabled,visibility:s.visibility,role:el.getAttribute('role')||el.localName,
        fluentFocus:el.hasAttribute('data-fui-focus-visible'),classes:el.className}
    }
    const active=document.activeElement
    return {helper:nodeInfo(document.querySelector('button')),visible:nodeInfo(document.querySelector('#log')),
      focused:active===document.body?null:active.getAttribute('aria-label')||active.textContent,
      domEvents:window.events,background:getComputedStyle(document.querySelector('.fui-FluentProvider')).backgroundColor}
  })
}

function checkControls({helper,visible,focused},label){
  assert.equal(helper.text,label)
  assert.equal(helper.role,'button')
  assert(helper.classes.split(' ').includes('fui-Button'))
  assert.equal(helper.disabled,false)
  assert.equal(helper.focused,focused===label)
  assert.equal(visible.element,'SPAN')
  assert.equal(visible.focused,false)
  for(const [node,weight] of [[helper,'600'],[visible,'400']]){
    assert.equal(node.visibility,'visible')
    assert(node.width>0 && node.height>0 && node.color && node.background)
    assert.equal(node.fontSize,'14px')
    assert.equal(node.fontWeight,weight)
    assert.equal(node.lineHeight,'20px')
    assert(node.fontFamily.includes('Segoe UI'))
  }
}

function checkImage(meta,state){
  checkControls(meta,'Switch')
  const active=state!=='L'
  assert.equal(meta.focused,active?'Switch':null)
  assert.equal(meta.helper.focusVisible,active)
  assert.equal(meta.helper.fluentFocus,active)
  assert.equal(meta.visible.text,'Events '+state)
  assert.equal(meta.domEvents.filter(e=>e[0]==='click'&&e[1]==='Switch'&&e[4]).length,state.length-1)
}

// Keep input capture ahead of the React request in the raw trace. The visible
// consumer string follows the request, input and change order in sliders.py.
function checkSlider(meta){
  checkControls(meta,'Change step')
  let tail=''
  for(let i=0;i<meta.log.length;i++){
    const [name,kind,value,type]=meta.log[i]
    assert.equal(type,'Event')
    if(kind==='input'){
      assert.deepEqual(meta.log[++i],[name,'request',value,'input'])
      tail='U'+value+'I'+value
    }else{
      assert.equal(kind,'change')
      tail+='C'+value
    }
  }
  assert.equal(meta.visible.text,'Events '+meta.log.length+' '+tail+'|end')
  const selected=meta.rows.filter(r=>r.focused)
  if(meta.action?.clickAt){
    assert.deepEqual(selected,[])
    assert.equal(meta.hit,'Change step')
    assert.equal(meta.focused,'Change step')
    assert(meta.helper.hover && !meta.helper.focusVisible)
  }else if(meta.action){
    assert.equal(selected.length,1)
    assert.equal(meta.focused,selected[0].label)
  }else assert.equal(meta.focused,null)
}
module.exports={observe,controls,checkImage,checkSlider}
