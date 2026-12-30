import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, Card, CardPreview, FluentProvider, Listbox, Option, Table, TableBody, TableCell,
  TableCellActions, TableRow, TagPicker, TagPickerButton, TagPickerControl, TagPickerGroup,
  TagPickerList, TagPickerOption,
  webLightTheme, webDarkTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const tile = {width:64, height:56, background:'#426a98'}
const selected = ['A']

function Column(){
  return <div data-column="" style={{...stack,gap:16,width:300}}>
    <Card size="medium" orientation="horizontal"><CardPreview><div style={tile}/></CardPreview><div>First</div></Card>
    <Card size="small" orientation="horizontal"><div>Last</div><CardPreview><div style={tile}/></CardPreview></Card>
    <Card size="large" orientation="horizontal"><CardPreview><div style={tile}/></CardPreview><div>First</div></Card>
    <Card size="medium" orientation="horizontal"><div>Last</div><CardPreview><div style={tile}/></CardPreview></Card>
    <Listbox aria-label="Palette" defaultSelectedOptions={selected}><Option value="A">Amber</Option><Option value="B">Blue</Option></Listbox>
    <Listbox aria-label="Palette" multiselect defaultSelectedOptions={selected}><Option value="A">Amber</Option><Option value="B">Blue</Option></Listbox>
    <Table aria-label="File actions">
      <TableBody>
        <TableRow>
          <TableCell><span>Draft</span><TableCellActions visible><Button>Edit</Button></TableCellActions></TableCell>
        </TableRow>
      </TableBody>
    </Table>
    <TagPicker size="medium">
      <TagPickerControl aria-label="People">
        <TagPickerGroup aria-label="Chosen"/>
        <TagPickerButton aria-label="People" placeholder="Invite"/>
      </TagPickerControl>
      <TagPickerList><TagPickerOption value="A">Amber</TagPickerOption></TagPickerList>
    </TagPicker>
    <TagPicker size="large">
      <TagPickerControl aria-label="People">
        <TagPickerGroup aria-label="Chosen"/>
        <TagPickerButton aria-label="People" placeholder="Invite"/>
      </TagPickerControl>
      <TagPickerList><TagPickerOption value="A">Amber</TagPickerOption></TagPickerList>
    </TagPicker>
    <TagPicker size="extra-large">
      <TagPickerControl aria-label="People">
        <TagPickerGroup aria-label="Chosen"/>
        <TagPickerButton aria-label="People" placeholder="Invite"/>
      </TagPickerControl>
      <TagPickerList><TagPickerOption value="A">Amber</TagPickerOption></TagPickerList>
    </TagPicker>
  </div>
}

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Column/>
      <div dir="ltr"><Column/></div>
      <div dir="rtl"><Column/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
