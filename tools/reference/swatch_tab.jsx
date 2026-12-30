import React from 'react'
import {createRoot} from 'react-dom/client'
import {SwatchPicker, ColorSwatch, Button, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const swatches = [['Red','#c4314b'],['Blue','#0078d4'],['Mint','#00ad56'],['Gold','#f7b500']]
const names = {ArrowRight:'R', ArrowLeft:'L', ArrowUp:'U', ArrowDown:'D', Home:'H', End:'E'}

function Page() {
  const [mode, setMode] = React.useState('tab')
  const [history, record] = React.useState('')
  const [keys, append] = React.useState('')
  function observe(event) {
    if (mode !== 'tab' || !names[event.key]) return
    const code = event.defaultPrevented ? 'X' : names[event.key]
    append(value => value + code)
  }
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}} onKeyDown={observe}>
      <Button>Before</Button>
      <SwatchPicker aria-label="Palette" defaultSelectedValue="Blue" focusMode={mode}
        onSelectionChange={(_,data) => record(value => value + '[' + data.selectedValue + ']')}>
        {swatches.map(([name,color]) =>
          <ColorSwatch key={name} aria-label={name} value={name} color={color} disabled={name === 'Mint'}/>)}
      </SwatchPicker>
      <Button>After</Button>
      <Button onClick={()=>setMode(mode === 'tab' ? 'arrow' : 'tab')}>Switch mode</Button>
      <span id="mode">Mode {mode}.</span>
      <span id="log">History {history}.</span>
      <span id="keys">Keys {keys}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
