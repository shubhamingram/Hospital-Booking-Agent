#1 Imports - For hospital room booking - Boto3, json, and uuid
import json
import boto3
import uuid

#2 Create a client connection
client = boto3.client('dynamodb')

#3 Lambda handler to process hospital room booking
def lambda_handler(event, context):
    print(f"The user input from Agent is: {event}")

    #4 Retrieve data from event - patientName, checkInDate, numberOfNights, roomType    
    input_data = event['requestBody']['content']['application/json']['properties']
    for item in input_data:
        if item['name'] == 'patientName':
            patientName = item['value']
        elif item['name'] == 'checkInDate':
            checkInDate = item['value']
        elif item['name'] == 'numberOfNights':
            numberOfNights = item['value']
        elif item['name'] == 'roomType':
            roomType = item['value']    

    print(f"Patient: {patientName}, Date: {checkInDate}, Room: {roomType}, Nights: {numberOfNights}")

    #5 Query DynamoDB for the specific date (alias 'date' because it's a reserved keyword)
    response = client.query(
        TableName='hospitalroomavailabilitydb',
        KeyConditionExpression='#d = :d_val',
        ExpressionAttributeNames={'#d': 'date'},
        ExpressionAttributeValues={':d_val': {'S': checkInDate}}
    )

    items = response.get('Items', [])
    print(f"Query result: {items}")

    #6 Extract room inventory for the requested room type
    room_inventory_data = {}
    for item in items:
        rt = item['room_type']['S']
        inv = int(item['room_inventory']['N'])
        room_inventory_data[rt] = inv

    current_inventory = room_inventory_data.get(roomType, 0)
    print(f"Available inventory for {roomType}: {current_inventory}")

    #7 If inventory = 0; send error message to user
    if current_inventory == 0:
        response = {
            'statusCode': 404,
            'body': json.dumps({'error': f"No {roomType} available on {checkInDate}"})
        }
        print(response)
        return response  

    #8 Generate unique booking ID
    bookingID = str(uuid.uuid4())

    #9 Store the booking in hospitalRoomBookingTable
    client.put_item(
        TableName='hospitalroombookingdb',
        Item={
            'bookingID': {"S": bookingID},
            'checkInDate': {"S": checkInDate},
            'roomType': {"S": roomType},
            'patientName': {"S": patientName},
            'numberOfNights': {"N": str(numberOfNights)}
        }
    )
    print(f"Booking stored: {bookingID}")

    #10 Prepare response for Bedrock Agent
    response_body = {
        'application/json': {
            'body': json.dumps({'bookingID': bookingID})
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
