import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Tooltip,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Page(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{display:'flex',height:'100vh',flexDirection:'column',alignItems:'center',paddingTop:12,gap:60}}>
    <Tooltip withArrow content="Show settings" relationship="description">
      <Button>Settings</Button>
    </Tooltip>
    <Tooltip withArrow content="Restore defaults" relationship="description" appearance="inverted">
      <Button>Reset</Button>
    </Tooltip>
    <FluentProvider dir="rtl">
      <Tooltip withArrow content="مشاركة الملفات مع فريق العمل" relationship="description" positioning="below-start">
        <Button>Share</Button>
      </Tooltip>
    </FluentProvider>
    <Tooltip withArrow content="Save changes" relationship="description" positioning="after-top">
      <Button>Save</Button>
    </Tooltip>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
