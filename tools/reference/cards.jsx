import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Card,CardHeader,CardFooter,CardPreview,Button} from '@fluentui/react-components'

window.actions=[]
const action = label => <Button onClick={()=>window.actions.push(label)}>{label}</Button>
const tile = <div style={{width:32,height:32,background:'#107c10'}}/>
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:16,padding:16,minHeight:480,boxSizing:'border-box'}}>
    <Card>
      <CardHeader image={tile} header={<span>Report</span>} description={<span>Updated</span>} action={action('Open')}/>
      <CardFooter action={action('Share')}>{action('Save')}{action('Print')}</CardFooter>
    </Card>
    <Card appearance="filled-alternative" size="small">
      <CardHeader header={<span>Summary</span>} action={action('Read')}/>
    </Card>
    <Card appearance="outline" size="large" orientation="horizontal">
      {tile}<span>Details</span>{action('Edit')}
    </Card>
    <Card appearance="subtle" floatingAction={action('Pin')}>
      <CardHeader header={<span>Files</span>} description={<span>Drafts</span>}/>
    </Card>
    <CardPreview logo={tile} style={{height:72}}><div style={{background:'#0f548c'}}/></CardPreview>
  </FluentProvider>
)
