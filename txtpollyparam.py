import boto3
import sys
import os

s = sys.argv[1]

# Use environment variables for AWS credentials:
#   set AWS_ACCESS_KEY_ID=your_key
#   set AWS_SECRET_ACCESS_KEY=your_secret
polly_client = boto3.Session(
    aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],
    aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],
    region_name='us-east-1'
).client('polly')

response = polly_client.synthesize_speech(VoiceId='Salli', 
    OutputFormat='mp3', 
    Text = s)

with open('speech.mp3', 'wb') as f:
    f.write(response['AudioStream'].read())

command = 'ffmpeg -i speech.mp3 -af "volume=3.5" speech2.mp3 -y'
print(command)
os.system(command)
os.system("ffplay -nodisp -autoexit speech2.mp3")
