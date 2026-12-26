"""Writes support-desk.json, the workflow imported into n8n. Edit here, not in the JSON."""
import json
from pathlib import Path

CORE = "http://127.0.0.1:8010/api/requests"
RETRY = {"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 2000}
nodes, links = [], {}


def node(name, kind, version, x, y, parameters, **extra):
    nodes.append({"id": f"node-{len(nodes) + 1}", "name": name, "type": f"n8n-nodes-base.{kind}",
                  "typeVersion": version, "position": [x, y], "parameters": parameters, **extra})


def link(source, target, output=0):
    outputs = links.setdefault(source, {"main": []})["main"]
    while len(outputs) <= output:
        outputs.append([])
    outputs[output].append({"node": target, "type": "main", "index": 0})


def post(url, body, **options):
    return {"method": "POST", "url": url, "sendBody": True, "specifyBody": "json",
            "jsonBody": body, "options": {"timeout": 60000, **options}}


def condition(left, operator, right, index=0):
    return {"id": f"c{index}", "leftValue": left, "rightValue": right, "operator": operator}


def if_node(*conditions):
    return {"conditions": {"combinator": "and", "conditions": list(conditions),
                           "options": {"caseSensitive": True, "typeValidation": "strict", "version": 2,
                                       "leftValue": ""}}, "options": {}}


def respond(code, body):
    return {"respondWith": "json", "responseBody": body, "options": {"responseCode": code}}


equals = {"type": "string", "operation": "equals"}
request = "$('Classify and draft').item.json"

node("New request", "webhook", 2, 0, 300,
     {"httpMethod": "POST", "path": "support", "responseMode": "responseNode",
      "authentication": "headerAuth", "options": {}},
     webhookId="support-desk-intake",
     # n8n rejects calls without the header. The secret lives in n8n, not in this file.
     credentials={"httpHeaderAuth": {"id": "supportdeskauth1", "name": "Support Desk webhook"}})
node("Classify and draft", "httpRequest", 4.2, 220, 300,
     post(CORE, "={{ JSON.stringify({ message: $json.body.message }) }}"),
     onError="continueErrorOutput", **RETRY)
node("Reply to caller", "respondToWebhook", 1.1, 440, 200,
     respond(202, "={{ JSON.stringify({ id: $json.id, status: 'waiting for approval' }) }}"))
node("Topic and confidence", "if", 2.2, 660, 200, if_node(
    condition(f"={{{{ {request}.route }}}}", equals, "standard", 1),
    condition(f"={{{{ {request}.confidence }}}}", {"type": "number", "operation": "gte"}, 0.7, 2)))
node("Normal queue", "set", 3.4, 880, 100, {"assignments": {"assignments": [
    {"id": "q1", "name": "queue", "type": "string", "value": "normal"}]}, "options": {}})
node("Specialist queue", "set", 3.4, 880, 300, {"assignments": {"assignments": [
    {"id": "q2", "name": "queue", "type": "string", "value": "specialist"}]}, "options": {}})
node("Register approval link", "httpRequest", 4.2, 1100, 200,
     post(f"={CORE}/{{{{ {request}.id }}}}/resume-url",
          "={{ JSON.stringify({ url: $execution.resumeUrl }) }}"), **RETRY)
node("Wait for a person", "wait", 1.1, 1320, 200,
     {"resume": "webhook", "httpMethod": "POST", "options": {}}, webhookId="support-desk-approval")
node("Approved?", "if", 2.2, 1540, 200,
     if_node(condition("={{ $json.body.decision }}", equals, "approved")))
node("Send reply", "httpRequest", 4.2, 1760, 100,
     post(f"={CORE}/{{{{ {request}.id }}}}/deliver", "={}"), **RETRY)
node("Nothing is sent", "noOp", 1, 1760, 300, {})
node("Report failure", "respondToWebhook", 1.1, 440, 460,
     respond(502, "={{ JSON.stringify({ error: 'the support service is unavailable, try again' }) }}"))
node("Mark as failed", "stopAndError", 1, 660, 460,
     {"errorMessage": "Support service failed after 3 attempts"})

link("New request", "Classify and draft")
link("Classify and draft", "Reply to caller")
link("Classify and draft", "Report failure", 1)
link("Report failure", "Mark as failed")
link("Reply to caller", "Topic and confidence")
link("Topic and confidence", "Normal queue")
link("Topic and confidence", "Specialist queue", 1)
link("Normal queue", "Register approval link")
link("Specialist queue", "Register approval link")
link("Register approval link", "Wait for a person")
link("Wait for a person", "Approved?")
link("Approved?", "Send reply")
link("Approved?", "Nothing is sent", 1)

Path(__file__).with_name("support-desk.json").write_text(json.dumps(
    {"id": "supportdesk00001", "name": "Support Desk", "active": False, "nodes": nodes,
     "connections": links, "settings": {"executionOrder": "v1", "saveDataSuccessExecution": "all",
                                        "saveDataErrorExecution": "all"}}, indent=2) + "\n")
