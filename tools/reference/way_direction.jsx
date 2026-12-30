import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, Accordion, AccordionItem, AccordionHeader, AccordionPanel,
  Tab, TabList, Breadcrumb, BreadcrumbItem, BreadcrumbButton, BreadcrumbDivider,
  webLightTheme, webDarkTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M3 3H17V9H9V17H3Z"/>
</svg>

function Column(){
  return <div data-column="" style={{...stack,gap:10,width:300}}>
    <Breadcrumb aria-label="Home" size="small">
      <BreadcrumbItem><BreadcrumbButton href="#Home" icon={icon}>Home</BreadcrumbButton></BreadcrumbItem>
      <BreadcrumbDivider/>
      <BreadcrumbItem><BreadcrumbButton current>Tasks</BreadcrumbButton></BreadcrumbItem>
    </Breadcrumb>
    <Breadcrumb aria-label="Notes" size="medium">
      <BreadcrumbItem><BreadcrumbButton href="#Notes" icon={icon}>Notes</BreadcrumbButton></BreadcrumbItem>
      <BreadcrumbDivider/>
      <BreadcrumbItem><BreadcrumbButton current>Teams</BreadcrumbButton></BreadcrumbItem>
    </Breadcrumb>
    <Breadcrumb aria-label="Mail" size="large">
      <BreadcrumbItem><BreadcrumbButton href="#Mail" icon={icon}>Mail</BreadcrumbButton></BreadcrumbItem>
      <BreadcrumbDivider/>
      <BreadcrumbItem><BreadcrumbButton current>Drafts</BreadcrumbButton></BreadcrumbItem>
    </Breadcrumb>
    <TabList size="medium" aria-label="News" defaultSelectedValue="News">
      <Tab value="News" icon={icon}>News</Tab>
      <Tab value="Files">Files</Tab>
      <Tab value="Pages">Pages</Tab>
    </TabList>
    <TabList size="small" aria-label="Small" defaultSelectedValue="Details" vertical>
      <Tab value="Small" icon={icon}>Small</Tab>
      <Tab value="Details">Details</Tab>
    </TabList>
    <TabList size="medium" aria-label="Medium" defaultSelectedValue="Medium" vertical>
      <Tab value="Medium" icon={icon}>Medium</Tab>
      <Tab value="Work">Work</Tab>
    </TabList>
    <TabList size="large" aria-label="Large" defaultSelectedValue="Large" vertical>
      <Tab value="Large" icon={icon}>Large</Tab>
      <Tab value="Next">Next</Tab>
    </TabList>
    <Accordion multiple collapsible defaultOpenItems={['Reports','Folder']}>
      <AccordionItem value="Display">
        <AccordionHeader size="small" expandIconPosition="start">Display</AccordionHeader>
        <AccordionPanel><span>Display options</span></AccordionPanel>
      </AccordionItem>
      <AccordionItem value="Reports">
        <AccordionHeader size="medium" expandIconPosition="start" icon={icon}>Reports</AccordionHeader>
        <AccordionPanel><span>Reports options</span></AccordionPanel>
      </AccordionItem>
      <AccordionItem value="Print">
        <AccordionHeader size="large" expandIconPosition="end">Print</AccordionHeader>
        <AccordionPanel><span>Print options</span></AccordionPanel>
      </AccordionItem>
      <AccordionItem value="Folder">
        <AccordionHeader size="extra-large" expandIconPosition="end" icon={icon}>Folder</AccordionHeader>
        <AccordionPanel><span>Folder options</span></AccordionPanel>
      </AccordionItem>
      <AccordionItem value="Projects">
        <AccordionHeader size="medium" expandIconPosition="end" icon={icon}>Projects</AccordionHeader>
        <AccordionPanel><span>Projects options</span></AccordionPanel>
      </AccordionItem>
      <AccordionItem value="Storage">
        <AccordionHeader size="large" expandIconPosition="start" icon={icon}>Storage</AccordionHeader>
        <AccordionPanel><span>Storage options</span></AccordionPanel>
      </AccordionItem>
    </Accordion>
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
