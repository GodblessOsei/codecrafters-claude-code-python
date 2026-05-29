import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI
#from openrouter import OpenRouter



API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    #use free model else default to antropic(only for test success)
    model = os.getenv(
        "OPENROUTER_MODEL",
        "anthropic/claude-haiku-4.5"
    )
    '''
    RESPONSE STRUCTURE
    {
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": null,
        "tool_calls": [
          {
            "id": "call_abc123",
            "type": "function",
            "function": {
              "name": "Read",
              "arguments": "{\"file_path\": \"/path/to/file.txt\"}"
            }
          }
        ]
      },
      "finish_reason": "tool_calls"
    }
  ]
}
    '''
    messages=[{"role": "user", "content": args.p}] 
    # Agent loop

    while True:
        
        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            #tools list below
            tools = [{
                    "type": "function", 
                    "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path":{
                                "type":"string",
                                "description": "The path to the file to read",
                            }
                        },
                        "required":["file_path"]
                    },
                    }
                },
                {
                    "type":"function",
                    "function": {
                        "name": "Write",
                        "description": "Write content to a file",
                        "parameters": {
                            "type":"object",
                            "required": ["file_path","content"],
                            "properties":{
                                "file_path": {
                                    "type":"string",
                                    "description":"The path of the file to write to"
                                },
                                "content":{
                                    "type":"string",
                                    "description":"The content to write to the file"
                                }
                            }
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Bash",
                        "description": "Execute a shell command",
                        "parameters": {
                            "type": "object",
                            "required": ["command"],
                            "properties": {
                                "command": {
                                    "type": "string",
                                    "description": "The command to execute"
                                }
                            }
                        }
                    }
                }
               
            ]
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        
        # Append the response message to messages
        messages.append(chat.choices[0].message)
    
        # You can use print statements as follows for debugging, they'll be visible when running tests.
        print("Logs from your program will appear here!", file=sys.stderr)

        #get the tools list
        tools = chat.choices[0].message.tool_calls

        if not tools or len(tools) == 0 :
            print(chat.choices[0].message.content)
            return # no tools found

        for tool_call in tools:
            result = execute_tool(tool_call)
            messages.append({
                "role":"tool",
                "tool_call_id": tool_call.id,
                "content":json.dumps(result)
            })

def execute_tool(tool_call):
    '''
        Executes a tool call

        Parameters:
            tool_call(ChatCompletionMessageToolCall): The tool object to execute
        
        Returns:
            string: results from a executed tool
    '''
    if tool_call.function.name == "Read":
        # Parsae the JSON arrguments (string)
        args = json.loads(tool_call.function.arguments)
        path = args["file_path"]
        with open(path, "r") as file:
            content = file.read()
        return content
    
    if tool_call.function.name == "Write":
        # Parsae the JSON arrguments (string)
        args = json.loads(tool_call.function.arguments)
        path = args["file_path"]
        content = args["content"]
        with open(path, "w") as file:
            file.write(content)
        return content
    
    if tool_call.function.name == "Bash":
        # Parsae the JSON arrguments (string)
        args = json.loads(tool_call.function.arguments)
        command = args["command"]
        results = subprocess.run(
            command,
            shell=True,
            text=True,
            capture_output=True
        )

        return  results.stdout if results.returncode == 0 else results.stderr


        
if __name__ == "__main__":
    main()
