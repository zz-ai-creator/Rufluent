import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Dropdown, FluentProvider, Option, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const titles = [
  'English (system language)',
  '简体中文（使用系统语言）',
  '繁體中文（使用系統語言）',
  '日本語（システムの言語）',
  '한국어 (시스템 언어 사용)',
]
const captionStyle = {minWidth:0, whiteSpace:'nowrap', overflow:'hidden', textOverflow:'ellipsis'}
// Fluent resets inline widths when autoSize includes the horizontal axis.
// Let it shift along that axis and flip above when there is no space below.
const positioning = {position:'below', align:'start', fallbackPositions:['above-start'], autoSize:'height'}

function Page() {
  const [language, setLanguage] = React.useState(0)
  const [selected, setSelected] = React.useState('system')
  const title = titles[language]
  const value = selected === 'system' ? title : 'Auto'
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div className="toolbar" style={{display:'flex', height:64, padding:'0 16px', alignItems:'center'}}>
      <Button onClick={() => setLanguage(index => (index + 1) % titles.length)}>Next language</Button>
    </div>
    <div className="pane" style={{height:144, overflowY:'auto', scrollbarWidth:'none'}}>
      <div className="rows" style={{display:'flex', gap:20, alignItems:'flex-start', padding:'52px 16px 100px'}}>
        {[250, 180, 108, 96].map(width =>
          <div key={width} style={{display:'flex', flexDirection:'column', flexShrink:0, width}}>
            <Dropdown aria-label={'Language ' + width}
              style={width === 250 ? undefined : {minWidth:0, width:'100%'}}
              selectedOptions={[selected]} value={value}
              onOptionSelect={(_, data) => setSelected(data.optionValue)}
              button={{children:<span className="caption" style={captionStyle}>{value}</span>}}
              listbox={{style:{width:250, minWidth:250, maxWidth:250}}} positioning={positioning}>
              <Option value="system">{title}</Option>
              <Option value="auto">Auto</Option>
            </Dropdown>
          </div>
        )}
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
