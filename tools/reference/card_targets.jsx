import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Card, FluentProvider, webLightTheme} from '@fluentui/react-components'

function Targets() {
  const [history,set]=React.useState('')
  const record=x=>set(s=>s+x)
  return <FluentProvider theme={webLightTheme} style={{display:'flex',flexDirection:'column',padding:20,gap:20}}>
    <Card aria-label="Targets" defaultSelected={false} onSelectionChange={(_,d)=>record(d.selected?'Y':'N')}>
      <Button tabIndex={-1} onClick={()=>record('B')}><span>Manual</span></Button>
      <Button disabled>Disabled</Button>
      <Button onClick={()=>record('C')}><span className="selector">Child</span></Button>
    </Card>
    <Card aria-label="Pinned" defaultSelected={false} onSelectionChange={(_,d)=>record(d.selected?'P':'U')}
      floatingAction={<Button onClick={()=>record('F')}>Pin</Button>}>
      <div style={{height:32}}>Report</div>
    </Card>
    <Button onClick={()=>record('D')}>Done</Button>
    <span id="history">History {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Targets/>)
