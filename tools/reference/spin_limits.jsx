import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, SpinButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.requests = []
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
      {['Upper','Lower'].map(name=><SpinButton key={name} aria-label={name} id={name}
        min={3} max={5} defaultValue={name==='Upper'?3:5}
        incrementButton={{'aria-label':name+' up'}} decrementButton={{'aria-label':name+' down'}}
        onChange={(event,data)=>window.requests.push([name,data.value,Date.now()])}/>)}
    </div>
  </FluentProvider>
)
