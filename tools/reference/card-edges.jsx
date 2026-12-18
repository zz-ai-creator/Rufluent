import React from 'react'
import { createRoot } from 'react-dom/client'
import { Card, CardHeader, CardPreview, FluentProvider, webDarkTheme, webLightTheme } from '@fluentui/react-components'

const summary = 'A longer report title that wraps onto more than one line'
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',padding:16,gap:12,minHeight:'100vh',boxSizing:'border-box'}}>
    {['vertical','horizontal'].flatMap(orientation=>['small','medium','large'].map((size,i)=>{
      const id=orientation+'-'+size
      const preview=<CardPreview id={id+'-preview'} style={orientation==='vertical'?{height:36}:{width:64,height:64}}>
        <div style={{background:'#0f548c'}}/>
      </CardPreview>
      return <Card key={id} id={id} size={size} orientation={orientation}>
        {i!==0 && <div style={{height:20,width:32}}/>}
        {preview}
        {i!==2 && <div style={{height:20,width:32}}/>}
      </Card>
    }))}
    <Card id="floating" floatingAction={<span>Pin</span>}>
      <CardPreview id="floating-preview" style={{height:48}}><div style={{background:'#0f548c'}}/></CardPreview>
    </Card>
    <Card id="wrap"><CardHeader id="wrap-header" header={<span>{summary}</span>} description={<span>Notes</span>}/></Card>
    <Card id="nested-card">
      <div id="nested-wrapper" style={{display:'flex',flexDirection:'column'}}>
        <CardPreview id="nested-preview" style={{height:36}}><div style={{background:'#0f548c'}}/></CardPreview>
      </div>
    </Card>
  </FluentProvider>
)
