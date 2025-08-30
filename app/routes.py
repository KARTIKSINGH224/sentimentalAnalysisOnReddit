from flask import Blueprint, request, jsonify, render_template
from app.fetch_reddit_data import fetch_reddit_data
from app.analysis import analyze_sentiment
from app.graphs import generate_graphs
from app import db, cache
from app.models import SentimentAnalysis
from app.logger import configure_logger

sentiment_bp = Blueprint('sentiment', __name__, template_folder='templates')
logger = configure_logger()


# Home page
@sentiment_bp.route('/', methods=['GET'])
def index():
    return render_template(
        'index.html',
        topic=None,  # None is cleaner than ""
        sentiment_results=[],
        bar_chart_b64="",
        word_cloud_b64=""
    )


# Analyze route
@sentiment_bp.route('/analyze', methods=['POST', 'GET'])
@cache.cached(timeout=3600, key_prefix=lambda: request.form.get('topic') or request.args.get('topic', ''))
def analyze_sentiment_route():
    topic = request.form.get('topic') or request.args.get('topic')
    limit = int(request.form.get('num_records', 10))

    if not topic:
        return jsonify({'error': 'Topic is required'}), 400

    # Try fetching from DB first
    sentiment_results = SentimentAnalysis.query.filter_by(topic=topic).order_by(
        SentimentAnalysis.created_at.desc()
    ).limit(limit).all()

    if sentiment_results:
        logger.info('Data fetched from sentiment analysis table')
        sentiment_results = [
            {
                "title": record.title,
                "content": record.content,
                "sentiment": record.sentiment,
                "score": record.score
            }
            for record in sentiment_results
        ]
    else:
        # Fetch from Reddit + analyze
        posts = fetch_reddit_data(topic, limit)
        sentiment_results = analyze_sentiment(posts)

        # Save results in DB
        for result in sentiment_results:
            db.session.add(SentimentAnalysis(
                topic=topic,
                title=result['title'],
                content=result['content'],
                sentiment=result['sentiment'],  # ✅ include sentiment
                score=result['score']
            ))
        db.session.commit()

    # ✅ Always generate graphs (whether data is from DB or new fetch)
    bar_chart_b64, word_cloud_b64 = generate_graphs(sentiment_results, topic)

    # Render template with results
    return render_template(
        'index.html',
        topic=topic,
        sentiment_results=sentiment_results,
        bar_chart_b64=bar_chart_b64,
        word_cloud_b64=word_cloud_b64
    )
