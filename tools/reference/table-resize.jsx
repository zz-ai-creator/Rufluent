import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableHeaderCell,TableRow,TableBody,TableCell,TableResizeHandle,Button} from '@fluentui/react-components'

function Columns() {
  const [width,setWidth]=React.useState(180)
  const [active,setActive]=React.useState(false)
  const [log,setLog]=React.useState('')
  const handle=React.useRef(null),previous=React.useRef(null),start=React.useRef(null)
  function resize(w){setWidth(Math.min(300,Math.max(80,w)))}
  function key(e) {
    if (e.key==='ArrowRight'||e.key==='ArrowLeft') {
      resize(width+(e.key==='ArrowRight'?1:-1)*(e.shiftKey?5:20))
    } else if (['Enter','Escape',' '].includes(e.key)) {
      e.currentTarget.blur()
    } else return
    e.preventDefault()
    e.stopPropagation()
  }
  React.useEffect(()=>{
    function move(e){if(start.current)resize(start.current.width+e.clientX-start.current.x)}
    function end(){start.current=null}
    document.addEventListener('pointermove',move)
    document.addEventListener('pointerup',end)
    document.addEventListener('pointercancel',end)
    return ()=>{
      document.removeEventListener('pointermove',move)
      document.removeEventListener('pointerup',end)
      document.removeEventListener('pointercancel',end)
    }
  },[])
  React.useLayoutEffect(()=>{if(active)handle.current.focus()},[active])
  const aside=<TableResizeHandle ref={handle} role="separator" aria-hidden={!active}
    aria-label="Resize column" aria-valuetext={width+' pixels'} tabIndex={active?0:undefined}
    onBlur={()=>{setActive(false);previous.current.focus()}} onKeyDown={key}
    onPointerDown={e=>{start.current={x:e.clientX,width}}} onClick={()=>setLog(s=>s+'H')}/>
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:20,boxSizing:'border-box'}}>
    <Button ref={previous} onClick={()=>setActive(true)}>Resize name</Button>
    <Table aria-label="Documents" style={{width:400,tableLayout:'fixed',userSelect:window.noSelection?'none':'auto'}}>
      <TableHeader><TableRow>
        <TableHeaderCell style={{width,boxSizing:'border-box'}} onClick={()=>setLog(s=>s+'P')} aside={aside}>Name</TableHeaderCell>
        <TableHeaderCell>Owner</TableHeaderCell>
      </TableRow></TableHeader>
      <TableBody><TableRow><TableCell>Notes</TableCell><TableCell>Ada</TableCell></TableRow></TableBody>
    </Table>
    <span>Width {width} / Events {log}.</span>
    <Button>After</Button>
  </FluentProvider>
}
createRoot(document.querySelector('#app')).render(<Columns/>)
