

const toolLabels:Record<string, { running: string, finished: string }> =
    {search_policies: {
        "running": "Searching policies...",
        "finished": "Searched policies"
        },
    check_plan_eligibility: {
        "running": "Checking eligibility...",
        "finished": "Checked eligibility"
        },
    get_account : {
        "running": "Looking up account...",
        "finished": "Looked up account"
    },
    load_skill: {
        "running": "Loading procedure...",
        "finished": "Loaded procedure",
    }
    }

function SourcesList({part} : {part: any}) {

    return(
        <div>
            {part.output?.map((output:any, index: number) => (
                <div key={index}>
                    <p>{output.file_name}</p>
                    <p>{output.heading}</p>
                    <details><summary>Show text.</summary>{output.section_text}</details>
                </div>
            ))}
        </div>
    )

}

function EligibilityBadge({part} : {part: any}) {
    return(
        <div>
            <p>Eligibility: {part.output.eligible ? "Eligible" : "Not Eligible"}</p>
            <p>Reason: {part.output.reason}</p>
        </div>
    )
}

function AccountSummary({part} : {part: any}) {

    if( typeof part.output === 'string'){
        return (<div>
            {part.output}
        </div>)
    } else {
        return (<div>
            <p>
                Account Id: {part.output.accountId}
            </p>
            <p>
                Name: {part.output.name}
            </p>
            <p>
                Balance: {part.output.balance.toLocaleString('en-US', {style: 'currency', currency: 'USD'})}
            </p>
            <p>
                Days Due: {part.output.past_days_due}
            </p>
            </div>
       )
    }


}

function OutPutView({part, tempType, state, addTool}: { part: any, tempType: any, state: any, addTool: any }) {
    if(tempType === "search_policies" && state === "done"){
        return (
            <div>
                <SourcesList part={part}/>
            </div>
        )
    } else if (tempType === "check_plan_eligibility"  && state === "done"){
        return (
            <div>
                <EligibilityBadge part={part}/>
            </div>
        )
    } else if (tempType === "get_account"  && state === "done"){
        return (
            <div>
                <AccountSummary part={part}/>
            </div>
        )
    } else if (state === "awaiting-approval"){
        return (
            <ApprovalPrompt part={part} addTool={addTool}/>
        )
    } else {
        if(state === "done"){
            return ( <div>
                <summary>
                    Show Procedure:
                    <details>
                        {JSON.stringify(part.output)}
                    </details>
                </summary>
                </div>)
        }
        if(state === "error"){
            return (
                <div>
                    <p>{tempType}</p>
                    <p>{part.errorText}</p>
                </div>
            )
        }
        return null

    }


}

function ApprovalPrompt({part, addTool}: {part: any, addTool: any}) {
    const handleClickAccept = () => {
        addTool({id: part.approval.id, approved: true})
    }

    const handleClickReject = () => {
        addTool({id: part.approval.id, approved: false})
    }

    return(
        <div>
            <p>Enroll account {part.input.account_id} in {part.input.plan}?</p>
            <button type="button" onClick={handleClickAccept}>Approve</button>
            <button type="button" onClick={handleClickReject} >Reject</button>
        </div>
    )
}


/*
* (found: object with keys {accountId, name, balance, past_days_due}).
* (found: object with keys {file_name, heading, section_text})
* (found: object with keys {eligible, reason})
* */

export function ToolCard({part, addTool} : {part: any, addTool: any}){

    // object
    // map each tool name to two labels
    // search_policies, check_plan_eligibility, get_account


    let state: string;
    let tempType: string = "";
    let label: string = "";



    switch (part.state){
        case 'output-available':
            state = 'done';
            break;
        case 'output-error':
            state = 'error';
            break;
        case 'approval-requested':
            state = 'awaiting-approval'
            break;
        case 'approval-responded':
            state = 'processing'
            break;
        case 'output-denied':
            state = 'denied'
            break;
        default:
            state = 'running';
    }

    if (part.type.startsWith('tool-')){
        tempType = part.type.replace('tool-', '')
    }

    if(state === "running"){
        label = toolLabels[tempType]?.running ?? tempType
    } else if(state === "done"){
        label = toolLabels[tempType]?.finished ?? tempType
    } else if(state === "error"){
        label = "Error"
    } else if(state === "processing"){
        label = "Processing..."
    } else if(state === "denied"){
        label = "Enrollment rejected"
    } else if(state === "awaiting-approval"){
        label = "Waiting for approval"
    }


        return(
            <div className="tool-card">
                {label}
                <OutPutView part={part} tempType={tempType} state={state} addTool={addTool}/>
            </div>
        )




}

