import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Card,CardHeader,CardPreview,CardFooter,Button,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Demo(){
  const [log,setLog]=React.useState('')
  const action=(name,appearance='secondary')=><Button appearance={appearance} onClick={()=>setLog(s=>s+(name==='Share'?'H':name[0]))}>{name}</Button>
  const cover=(color,height)=><div style={{background:color,height}}/>
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:20,padding:20,height:620,boxSizing:'border-box',background:window.dark?'#1f1f1f':'#fafafa'}}>
    <Card aria-label="Project" floatingAction={action('Pin')}>
      <CardPreview logo={<div style={{width:32,height:32,background:'#ffb900'}}/>}>{cover('#005a9e',80)}</CardPreview>
      <CardHeader image={<div style={{width:36,height:36,background:'#008272'}}/>} header={<span>Quarterly report</span>}
        description={<span>Finance team</span>} action={action('Open')}/>
      <CardFooter action={action('Share')}>{action('Save','primary')}{action('Edit')}</CardFooter>
    </Card>
    <Card aria-label="Overview" orientation="horizontal" size="small" appearance="outline">
      <CardPreview style={{width:72}}>{cover('#038387',64)}</CardPreview>
      <CardHeader header={<span>Roadmap</span>}/>
      <CardFooter action={action('Read')}/>
    </Card>
    <Card aria-label="Summary" size="large" appearance="filled-alternative">
      <CardHeader header={<span>Release plan</span>} description={<span>Updated today</span>}/>
      <CardPreview>{cover('#5c2d91',48)}</CardPreview>
    </Card>
    <Card aria-label="Nested" appearance="subtle">
      <div><CardPreview>{cover('#c239b3',36)}</CardPreview></div>
    </Card>
    <span id="history">History {log}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
