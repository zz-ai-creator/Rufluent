import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, ProgressBar, SkeletonItem, Spinner,
  webDarkTheme, webLightTheme} from '@fluentui/react-components'

const standard = window.dark ? webDarkTheme : webLightTheme
const custom = {
  ...standard,
  colorCompoundBrandBackground: '#a64210',
  colorNeutralBackground6: '#b0e6dd',
  colorPaletteGreenBackground3: '#0b7377',
  colorPaletteDarkOrangeBackground3: '#e56717',
  colorPaletteRedBackground3: '#9e3175',
  colorNeutralStencil1: '#98acb7',
  colorNeutralStencil2: '#fce0b8',
  colorNeutralStencil1Alpha: 'rgba(126,68,184,0.4)',
  colorBrandStroke1: '#7a3db8',
  colorBrandStroke2Contrast: '#e3ba97',
  colorNeutralStrokeOnBrand2: '#8df7ce',
  colorNeutralStrokeAlpha2: 'rgba(255,194,50,0.5)',
  colorNeutralForegroundStaticInverted: '#ffe07d',
  strokeWidthThicker: '4px'
}
const column = {display:'flex', flexDirection:'column', gap:12}

function Demo() {
  const [active, setActive] = React.useState(true)
  return <FluentProvider theme={active ? custom : standard}
    style={{...column, padding:16, height:320, boxSizing:'border-box'}}>
    <FluentProvider theme={webLightTheme} style={column}>
      <Button onClick={() => setActive(v => !v)}>Change palette</Button>
      <ProgressBar aria-label="Nested" value={0.5} thickness="large"/>
    </FluentProvider>
    <ProgressBar aria-label="Upload" value={0.5} thickness="large"/>
    <ProgressBar aria-label="Saved" value={0.25} color="success" thickness="large"/>
    <ProgressBar aria-label="Space" value={0.75} color="warning" thickness="large"/>
    <ProgressBar aria-label="Retry" value={0.5} color="error" shape="square" thickness="large"/>
    <SkeletonItem/>
    <SkeletonItem appearance="translucent"/>
    <Spinner label="Loading"/>
    <div style={{backgroundColor:'#183043',padding:8}}>
      <Spinner appearance="inverted" size="small" label="Saving"/>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
