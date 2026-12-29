import {useEffect, useMemo, useRef, useState} from 'react'
import { useChat } from '@ai-sdk/react'
import { DefaultChatTransport, lastAssistantMessageIsCompleteWithApprovalResponses } from 'ai'
import {ToolCard} from './components/ToolCard'
import './App.css'

function App() {
    const bottomRef = useRef<HTMLDivElement>(null);
    const [text, setText] = useState('');
    const transport = useMemo(() =>
      new DefaultChatTransport({
        api: '/chat',

      }),[]);
    const {messages, sendMessage, status, stop, addToolApprovalResponse, error, setMessages} = useChat({transport, sendAutomaticallyWhen:lastAssistantMessageIsCompleteWithApprovalResponses});

    const handleSubmit = (e : any) => {
        e.preventDefault();
        sendMessage({text: text});
        setText('');
    }

    const stopHandler = (e:any) => {
        e.preventDefault();
        stop()
    }

    const retryLastRequest = () => {
      let value :number = -1;
      messages.findLastIndex((message, index) => {
           if (message.role === 'user') {
               value = index;
           }
      })

      const message = messages[value]
      const textPart = message.parts.find(part => part.type === 'text');


      if(textPart !== undefined){
          setMessages(messages.slice(0, value))
          sendMessage({ text: textPart.text });
      }
  }

  useEffect(() => {
      bottomRef.current?.scrollIntoView({behavior: 'smooth'})
  }, [messages])


  return (
    <>
        <div className="chat-container">
        <div className="chat-window">
            <header className="chat-window-header">Bank Chat</header>
                <div className="chat-messages">
                    {messages?.map((msg) => (
                        <div key={msg.id}>

                            <div>{msg.role}</div>
                            {msg.parts?.map((part, index) => {

                                if(part.type === 'text'){
                                    return(
                                        <div key={index}>
                                            <p >{part.text}</p>
                                        </div>

                                    )
                                } else if (part.type === 'step-start'){
                                    return null
                                } else {
                                    return(<div key={index}>
                                        <ToolCard part={part} addTool={addToolApprovalResponse}></ToolCard>
                                    </div>)

                                }
                            })}
                        </div>
                    ))} {error &&
                    <>
                        <p>Something went wrong. Please try again.</p>
                        <button onClick={retryLastRequest}>Retry</button>
                    </>}
                    <div ref={bottomRef}></div>
                </div>

        </div>

        <div className="form-window">
            <form className="form" onSubmit={handleSubmit}>
                <label aria-label="chat-input-text" htmlFor="chat-input" className="chat-input-label">Chat Input: </label>
                <input
                    className="chat-input"
                    id="chat-input"
                    type="text"
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    disabled={status!=='ready'}/>
                { status === 'streaming' || status === 'submitted' ?
                    <button type="button" onClick={stopHandler}>Stop</button> :
                    <button type="submit" disabled={status!=='ready'} >Submit</button>}

            </form>
            {status === 'submitted' ?
                <>
                    <div><p className="input-submitted">Input Submitted</p></div>
                </> : null}

        </div>
        </div>


    </>
  )
}

export default App
