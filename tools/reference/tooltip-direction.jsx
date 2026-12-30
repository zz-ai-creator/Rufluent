import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Tooltip,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Column({dir}){
  return <FluentProvider dir={dir} style={{width:400,display:'flex',flexDirection:'column',
    alignItems:'center',gap:80,paddingTop:96}}>
    <Tooltip content="Save all your changes before closing this window." relationship="description">
      <Button>Save</Button>
    </Tooltip>
    <Tooltip content="مشاركة الملفات مع فريق Project Orion اليوم" appearance="inverted" positioning="below-start" relationship="description">
      <Button>Share</Button>
    </Tooltip>
    <Tooltip content="ProjectOrionNightlyDeploymentReportNovember2026" relationship="label">
      <Button>Report</Button>
    </Tooltip>
    <Tooltip content={<><div className="title" style={{fontWeight:600}}>Release notes</div><div className="detail">Updated yesterday</div></>}
        relationship="description">
      <Button>Details</Button>
    </Tooltip>
  </FluentProvider>
}

function Page(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{display:'flex',height:'100vh'}}>
    <Column dir="ltr"/><Column dir="rtl"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
