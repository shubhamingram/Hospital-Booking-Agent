import json
import boto3

client = boto3.client('dynamodb')

def lambda_handler(event, context):
    print(f"The user input is {event}")

    # Extract the date value from the event
    user_input_date = event['parameters'][0]['value']

    # Query DynamoDB (alias 'date' since it's a reserved keyword)
    response = client.query(
        TableName='hospitalroomavailabilitydb',
        KeyConditionExpression='#d = :d',
        ExpressionAttributeNames={
            '#d': 'date'   # alias for reserved word
        },
        ExpressionAttributeValues={
            ':d': {'S': user_input_date}
        }
    )

    items = response.get('Items', [])
    print(f"Query result: {items}")

    # Convert DynamoDB result to simple dictionary
    room_data = {}
    for item in items:
        room_type = item['room_type']['S']
        room_inventory = int(item['room_inventory']['N'])
        room_data[room_type] = room_inventory

    # Format Bedrock Agent-compatible response
    response_body = {
        'application/json': {
            'body': json.dumps(room_data)
        }
    }

    action_response = {
        'actionGroup': event['actionGroup'],
        'apiPath': event['apiPath'],
        'httpMethod': event['httpMethod'],
        'httpStatusCode': 200,
        'responseBody': response_body
    }

    api_response = {
        'messageVersion': '1.0',
        'response': action_response,
        'sessionAttributes': event['sessionAttributes'],
        'promptSessionAttributes': event['promptSessionAttributes']
    }

    print(f"The final response is {api_response}")
    return api_response
