import React from 'react'
import {createRoot} from 'react-dom/client'
import {Combobox, Option, Button, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const original = ['Amber','Blue','Coral','Denim']
function Page() {
  const [mode, setMode] = React.useState('3')
  const [off, setOff] = React.useState(false)
  const [stop, setStop] = React.useState(false)
  const [cancel, setCancel] = React.useState(false)
  const [history, add] = React.useReducer((s, x) => s+x, '')
  const options = React.useMemo(() => {
    const names = {
      1: original.concat(Array.from({length:12}, (_,i) => 'Extra'+i)),
      2: ['Amber','Coral','Denim'], 4: [], 8: ['Denim','Blue','Amber','Coral']
    }[mode] ?? original
    return names.map(name => <Option key={name} value={name}>{name}</Option>)
  }, [mode])
  function capture(e) {
    if (!/^[0-9]$/.test(e.key)) {
      if (cancel) e.preventDefault()
      return
    }
    e.preventDefault()
    if (stop || '067'.includes(e.key)) e.stopPropagation()
    if (e.key === '6') setOff(x => !x)
    else if (e.key === '7') setStop(x => !x)
    else if (e.key === '0') setCancel(x => !x)
    else setMode(e.key)
  }
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div onKeyDownCapture={capture} style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      <Combobox disableAutoFocus={off} aria-label="Colors" placeholder="Choose a color"
        onInput={e=>add('('+e.target.value+')')}
        onOpenChange={(_,d)=>add(d.open?'+':'-')}
        onOptionSelect={(_,d)=>add('['+d.selectedOptions.join('')+']')}>
        {options}
      </Combobox>
      <Button>After</Button>
      <span id="history">{history}</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
