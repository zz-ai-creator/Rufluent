import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, CompoundButton, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.events = []
const icon = <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><path fill="currentColor" d="M8 8H32V32H8Z"/></svg>
const variants = [
  {appearance:'primary', icon},
  {size:'large', iconPosition:'after', icon},
  {size:'small', shape:'square'},
  {icon},
]
const columns = [
  [['Send','By email'], ['Review','Edit a copy'], ['Open the shared project folder','Recent documents'], ['Save','Keep a copy for the rest of the team']],
  [['Share','By message'], ['Export','Save as PDF'], ['Find the shared project folder','Saved documents'], ['Print','Make a copy for the rest of the team']],
]
function record(index) {
  window.events.push(index)
  document.getElementById('events').textContent = 'Events '+window.events.join('')+'.'
}
createRoot(document.getElementById('app')).render(<>
  <div style={{display:'flex'}}>
    {columns.map((items,col) =>
      <FluentProvider key={col} dir={col ? 'rtl' : 'ltr'} theme={window.dark ? webDarkTheme : webLightTheme}
        style={{display:'flex',flexDirection:'column',width:224,height:432,boxSizing:'border-box',padding:16,gap:16}}>
        {items.map(([label,detail],i) =>
          <CompoundButton key={label} {...variants[i]} secondaryContent={detail}
            onClick={()=>record(4*col+i)}>{label}</CompoundButton>)}
      </FluentProvider>)}
  </div>
  <span id="events">Events .</span>
</>)
