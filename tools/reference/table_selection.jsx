import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableBody,
  TableRow,TableHeaderCell,TableCell,TableSelectionCell} from '@fluentui/react-components'

function Files() {
  const [selected,setSelected] = React.useState(0)
  const [picked,setPicked] = React.useState(0)
  const [log,setLog] = React.useState('')
  function toggle(bit,id) {
    setSelected(n=>bit===3?(n===3?0:3):n^bit)
    setLog(s=>s+id)
  }
  const appearance=(active,tone)=>window.appearances&&active?tone:'none'
  return <>
    <Table aria-label="Documents">
      <TableHeader><TableRow>
        <TableSelectionCell checked={selected===3|| (selected===0?false:'mixed')}
          checkboxIndicator={{'aria-label':'Select all'}} onClick={()=>toggle(3,'A')}/>
        <TableHeaderCell scope="col">File</TableHeaderCell>
        <TableHeaderCell scope="col">Owner</TableHeaderCell>
      </TableRow></TableHeader>
      <TableBody>
        <TableRow appearance={appearance(selected&1,'brand')}>
          <TableSelectionCell checked={!!(selected&1)}
            checkboxIndicator={{'aria-label':'Select draft'}} onClick={()=>toggle(1,'D')}/>
          <TableCell>Draft</TableCell><TableCell>Ada</TableCell>
        </TableRow>
        <TableRow appearance={appearance(selected&2,'neutral')}>
          <TableSelectionCell subtle checked={!!(selected&2)}
            checkboxIndicator={{'aria-label':'Select notes'}} onClick={()=>toggle(2,'N')}/>
          <TableCell>Notes</TableCell><TableCell>Grace</TableCell>
        </TableRow>
      </TableBody>
    </Table>
    <Table size="small" aria-label="Destination">
      <TableHeader><TableRow>
        <TableSelectionCell type="radio" invisible/>
        <TableHeaderCell scope="col">Folder</TableHeaderCell>
        <TableHeaderCell scope="col">Access</TableHeaderCell>
      </TableRow></TableHeader>
      <TableBody>
        {['Inbox','Archive'].map((name,i)=><TableRow key={name} appearance={appearance(picked===i,'brand')}>
          <TableSelectionCell type="radio" checked={picked===i}
            radioIndicator={{'aria-label':name}} onClick={()=>{setPicked(i);setLog(s=>s+name[0])}}/>
          <TableCell>{name}</TableCell><TableCell>{i?'Read':'Edit'}</TableCell>
        </TableRow>)}
      </TableBody>
    </Table>
    <div id="history">History {log}.</div>
  </>
}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div className="files"><Files/></div>
  </FluentProvider>
)
