from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

app = Flask(__name__)

app.secret_key = 'top-secret'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///guestlist.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    quan = db.Column(db.Integer, nullable=False)
    comments = db.Column(db.Text)
    rel = db.Column(db.String(50), nullable=False)
    accommodations = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc))


with app.app_context():
    db.create_all()


@app.route('/')
def index():
    return redirect(url_for('profile'))


@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        quan = request.form.get('quan', '').strip()
        comments = request.form.get('comments', '').strip()
        rel = request.form.get('rel', '').strip()
        accommodations = request.form.get(
            'accommodations') == "yes"  # True if checked

        # Validation
        if not name or not email or not quan or not rel:
            error = "Please fill in all required fields"
            return render_template('profileForm.html', error=error)

        try:
            new_profile = Profile(
                name=name,
                email=email,
                quan=int(quan),
                comments=comments,
                rel=rel,
                accommodations=accommodations
            )

            db.session.add(new_profile)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            error = "Writing to the database failed. Please try again: " + \
                str(e)
            return render_template('profileForm.html', error=error)

        return render_template(
            'profileSuccess.html',
            name=name,
            email=email,
            quan=quan,
            comments=comments,
            rel=rel,
            accommodations=accommodations
        )

    return render_template('profileForm.html')


@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        rating = request.form.get('rating', '').strip()
        comment_text = request.form.get('feedback', '').strip()

        if not rating:
            error = "Please provide a rating"
            return render_template('feedbackForm.html', error=error)

        return render_template(
            'feedbackSuccess.html',
            rating=rating,
            comment=comment_text
        )

    return render_template('feedbackForm.html')


@app.route('/admin/profiles', methods=["GET", "POST"])
def admin_profiles():

    if request.method == "POST":
        name_filter = request.form.get('name_search')

        profiles = Profile.query.filter_by(name=name_filter).all()

        return render_template('admin_profiles.html', profiles=profiles, name_filter=name_filter)
    else:
        profiles = Profile.query.all()

    return render_template('admin_profiles.html', profiles=profiles)


@app.route('/admin/profiles/<name_filter>', methods=['GET', 'POST'])
def admin_profiles_josh(name_filter):

    name_filter = name_filter

    if request.method == "POST":
        name_filter = request.form.get('name_filter')

    profiles = Profile.query.filter_by(name=name_filter).all()

    return render_template('admin_profiles.html', profiles=profiles, name_filter=name_filter)


@app.route('/admin/profiles/AppendComments')
def admin_profiles_append_comments():
    try:
        profiles_to_update = Profile.query.filter_by(accommodations=True).all()
        for profile in profiles_to_update:
            if profile.comments is None:
                profile.comments = ""
            if "email accommodations form" not in profile.comments:
                profile.comments += " - email accommodations form"
        db.session.commit()
        return redirect(url_for('admin_profiles'))
    except Exception as e:
        db.session.rollback()
        error = f"Error updating profiles: {str(e)}"
        profiles = Profile.query.all()
        return render_template('admin_profiles.html', profiles=profiles, error=error)


@app.route('/admin/profiles/delete_first')
def admin_profiles_delete_first():
    try:
        all_profiles = Profile.query.order_by(Profile.id).all()

        if len(all_profiles) < 1:
            error = "No profiles to delete."
            profiles = Profile.query.all()
            return render_template('admin_profiles.html', profiles=profiles, error=error)

        first_profile = all_profiles[0]
        db.session.delete(first_profile)
        db.session.commit()

        return redirect(url_for('admin_profiles'))

    except Exception as e:
        db.session.rollback()
        error = f"Error deleting first profile: {str(e)}"
        profiles = Profile.query.all()
        return render_template('admin_profiles.html', profiles=profiles, error=error)


@app.route('/admin/profiles/deletebutton', methods=['POST'])
def admin_profiles_delete_button():
    try:
        profile_id = request.form.get('profileId', '').strip()
        profile_to_delete = Profile.query.filter_by(id=profile_id).first()

        if not profile_to_delete:
            error = f"No Profiles found with ID: {profile_id}"
            profiles = Profile.query.all()
            return render_template('admin_profiles.html', profiles=profiles, error=error)

        db.session.delete(profile_to_delete)
        db.session.commit()
        return redirect(url_for('admin_profiles'))

    except Exception as e:
        db.session.rollback()
        error = f"Error deleting first profile: {str(e)}"
        profiles = Profile.query.all()
        return render_template('admin_profiles.html', profiles=profiles, error=error)


@app.route('/admin/profiles/edit', methods=['GET', 'POST'])
def admin_profiles_edit():
    if request.method == 'POST':
        profile_id = request.form.get('profileId', type=int)
        
        if not profile_id:
            error = "No Profile ID provided"
            profiles = Profile.query.all()
            return render_template('admin_profiles.html', profiles=profiles, error=error)
        
        profile_to_update = Profile.query.filter_by(id=profile_id).first()
        
        if not profile_to_update:
            error = f"No Profile found with ID: {profile_id}"
            profiles = Profile.query.all()
            return render_template('admin_profiles.html', profiles=profiles, error=error)
        
        try:
            profile_to_update.name = request.form.get('name')
            profile_to_update.email = request.form.get('email')
            profile_to_update.quan = request.form.get('quan')
            profile_to_update.comments = request.form.get('comments')
            profile_to_update.rel = request.form.get('rel')
            profile_to_update.accommodations = (request.form.get('accommodations') == "yes")
            
            db.session.commit()
            return redirect(url_for('admin_profiles'))
        
        except Exception as e:
            db.session.rollback()
            error = f"Error updating profile: {str(e)}"
            profiles = Profile.query.all()
            return render_template('admin_profiles.html', profiles=profiles, error=error)
    
    # GET request
    profile_id = request.args.get('profileId', type=int)
    if not profile_id:
        error = "No Profile ID provided"
        profiles = Profile.query.all()
        return render_template('admin_profiles.html', profiles=profiles, error=error)
    
    profile = Profile.query.get_or_404(profile_id)
    return render_template('profileEdit.html', profile=profile)ge




    profile_id = request.args.get('profileId')
    

    if not profile_id:
        error = f"No Profiles found with ID: {profile_id}"
        profiles = Profile.query.all()
        return render_template('admin_profiles.html', profiles=profiles, error=error)

    profile_to_edit = Profile.query.filter_by(id=profile_id).first()

    if not profile_to_edit:
        error = f"No Profiles found with ID: {profile_id}"
        profiles = Profile.query.all()
        return render_template('admin_profiles.html', profiles=profiles, error=error)

    return render_template('profileEdit.html', profile=profile_to_edit)