import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Slider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const standard = window.dark ? webDarkTheme : webLightTheme
const custom = {
  ...standard,
  colorCompoundBrandBackground: '#a64210',
  colorCompoundBrandBackgroundHover: '#227456',
  colorCompoundBrandBackgroundPressed: '#7135ae',
  colorNeutralStrokeAccessible: '#918060',
  colorNeutralForegroundDisabled: '#836b75',
  colorNeutralBackgroundDisabled: '#dbc2a6',
  colorNeutralStroke1: '#2979ac',
  colorNeutralBackground1: '#ffe8c4',
  colorStrokeFocus2: '#ad1457'
}

function Demo() {
  const [copper, setCopper] = React.useState(true)
  const layout = {display:'flex', flexDirection:'column', gap:16, padding:16,
    boxSizing:'border-box', height:224, backgroundColor:standard.colorNeutralBackground1}
  return <FluentProvider theme={copper ? custom : standard} style={layout}
    onKeyDown={e => { if (e.key === 'Enter') setCopper(v => !v) }}>
    <Slider aria-label="Level" step={10} defaultValue={50}/>
    <Slider aria-label="Small" size="small" defaultValue={25}/>
    <Slider aria-label="Locked" disabled defaultValue={75}/>
    <FluentProvider theme={webLightTheme} style={{display:'flex', flexDirection:'column'}}>
      <Slider aria-label="Nested" step={10} defaultValue={50}/>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
