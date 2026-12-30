import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  FluentProvider, webLightTheme, webDarkTheme, Table, TableHeader, TableHeaderCell,
  TableRow, TableBody, TableCell, TableResizeHandle, Button,
} from '@fluentui/react-components'

function Columns() {
  const [mode, setMode] = React.useState(0)
  const [width, setWidth] = React.useState(180)
  const [active, setActive] = React.useState(false)
  const handle = React.useRef(null), edit = React.useRef(null)
  React.useLayoutEffect(()=>{if(active) handle.current.focus()},[active])
  function key(e) {
    const step = e.shiftKey ? 5 : 20
    if (e.key==='ArrowRight' || e.key==='ArrowLeft') {
      setWidth(Math.min(300,Math.max(80,width+(e.key==='ArrowRight'?step:-step))))
    } else if (['Enter','Escape',' '].includes(e.key)) {
      e.currentTarget.blur()
    } else return
    e.preventDefault()
    e.stopPropagation()
  }
  const aside=<TableResizeHandle ref={handle} role="separator" aria-hidden={!active}
    aria-label="Resize column" aria-valuetext={width+' pixels'} tabIndex={active?0:undefined}
    onBlur={()=>{setActive(false);edit.current.focus()}} onKeyDown={key}/>
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',display:'flex',flexDirection:'column',gap:16,padding:20,boxSizing:'border-box'}}>
    <div style={{display:'flex',gap:12}}>
      <Button onClick={()=>setMode((mode+1)%4)}>Next</Button>
      <Button ref={edit} onClick={()=>setActive(true)}>Resize name</Button>
    </div>
    <FluentProvider dir={[1,2].includes(mode)?'rtl':'ltr'}>
      <div dir={[1,3].includes(mode)?'rtl':'ltr'}>
        <Table aria-label="Documents" style={{tableLayout:'fixed'}}>
          <TableHeader><TableRow>
            <TableHeaderCell style={{width,boxSizing:'border-box'}} aside={aside}>Name</TableHeaderCell>
            <TableHeaderCell>Owner</TableHeaderCell>
          </TableRow></TableHeader>
          <TableBody><TableRow><TableCell>דוח 2026</TableCell><TableCell>عمر</TableCell></TableRow></TableBody>
        </Table>
      </div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.querySelector('#app')).render(<Columns/>)
