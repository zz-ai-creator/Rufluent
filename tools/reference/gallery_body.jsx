import React from 'react'
import {createRoot} from 'react-dom/client'
import {Body1, Button, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'
const theme=window.dark?webDarkTheme:webLightTheme
function Panel({message}){
  return <div className="panel" style={{width:596}}>
    <FluentProvider theme={theme}>
      <div className="reviewSchedule">
        <div style={{display:'flex',justifyContent:'flex-end'}}><Button>More 2</Button></div>
        <Body1>{message}</Body1>
      </div>
    </FluentProvider>
    <FluentProvider theme={theme} style={{backgroundColor:'transparent'}}>
      <div className="noteActions"><Button>Back to reviewers</Button><Button>Review notes</Button></div>
    </FluentProvider>
  </div>
}
createRoot(document.querySelector('main')).render(<div className="page">
  <Panel message=""/><Panel message="More actions: Print, Export"/>
</div>)