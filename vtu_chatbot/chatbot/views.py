
import json
import re

from django.conf import settings
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from django.db.models import Q

from openai import OpenAI

from .models import FAQ, ChatHistory


def home(request):
    return render(request, 'chatbot/index.html')


def get_faq_context(message):
    """Find relevant FAQ records."""

    words = re.findall(r'\w+', message.lower())

    query = Q()

    for word in words:
        if len(word) > 2:
            query |= Q(question__icontains=word)

    faqs = FAQ.objects.filter(query).distinct()[:8]

    context = []
    sources = []

    for faq in faqs:
        context.append(
            f"Question: {faq.question}\n"
            f"Answer: {faq.answer}"
        )

        if faq.source_url and faq.source_url not in sources:
            sources.append(faq.source_url)

    return "\n\n".join(context), sources


def generate_ai_answer(message, faq_context):

    api_key = settings.OPENAI_API_KEY

    if not api_key:
        raise ValueError(
            "OpenAI API key is missing. Check your .env file."
        )

    client = OpenAI(api_key=api_key)

    instructions = """
    You are VTU Smart Assistant.

    Help students with Visvesvaraya Technological University.

    Answer in simple and clear English.

    Use the supplied FAQ information as your primary
    source for university-specific answers.

    Never invent examination dates, results, fees,
    admission rules, eligibility or university circulars.

    If the supplied FAQ information does not answer
    the question, clearly say that the information
    is not currently available in the knowledge base.

    Suggest checking https://vtu.ac.in/en/

    You are an independent AI assistant, not an
    official VTU representative.
    """

    prompt = f"""
    STUDENT QUESTION:
    {message}

    AVAILABLE VTU FAQ INFORMATION:
    {faq_context if faq_context else "No matching FAQ records found."}

    Answer accurately. Do not invent university-specific facts.
    """

    response = client.responses.create(
        model=settings.OPENAI_CHAT_MODEL,
        instructions=instructions,
        input=prompt
    )

    answer = response.output_text

    if not answer:
        raise ValueError("The AI returned an empty response.")

    return answer


@require_POST
@csrf_protect
def chat_response(request):

    try:
        data = json.loads(request.body)

        message = data.get('message', '').strip()

        if not message:
            return JsonResponse({
                'response': 'Please enter your question.'
            }, status=400)

        if len(message) > 1000:
            return JsonResponse({
                'response': 'Please keep your question below 1000 characters.'
            }, status=400)

        # Search FAQ database
        faq_context, sources = get_faq_context(message)

        # Generate AI response
        answer = generate_ai_answer(message, faq_context)

        # Save conversation
        ChatHistory.objects.create(
            user_message=message,
            bot_response=answer
        )

        # Return JSON response
        return JsonResponse({
            'response': answer,
            'source': (
                sources[0]
                if sources
                else 'https://vtu.ac.in/en/'
            )
        })

    except json.JSONDecodeError:
        return JsonResponse({
            'response': 'Invalid JSON request.'
        }, status=400)

    except Exception as error:

        print("VTU Chatbot Error:", repr(error))

        return JsonResponse({
            'response': (
                'The AI assistant is temporarily unavailable. '
                'Please check the server terminal for the error.'
            ),
            'source': 'https://vtu.ac.in/en/'
        }, status=500)
