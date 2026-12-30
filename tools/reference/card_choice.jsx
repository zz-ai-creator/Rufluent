import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Card,CardHeader,Button,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Choice(){
  const [history,set]=React.useState('')
  const record=value=>set(s=>s+value)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:20,padding:20,height:380,boxSizing:'border-box',background:window.dark?'#1f1f1f':'#fafafa'}}>
    {['Local','Archive','Rejected','Locked'].map((name,index)=>
      <Card key={name} aria-label={name} appearance={['filled','outline','filled-alternative','subtle'][index]}
        defaultSelected={index===2?undefined:index===1} selected={index===2?false:undefined} disabled={index===3}
        onSelectionChange={(event,data)=>record(name[0]+Number(data.selected))}>
        <CardHeader header={<span>{name}</span>} action={index===0?<Button onClick={()=>record('O')}>Open</Button>:undefined}/>
      </Card>)}
    <Button onClick={()=>record('D')}>Done</Button>
    <span id="history">History {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Choice/>)
