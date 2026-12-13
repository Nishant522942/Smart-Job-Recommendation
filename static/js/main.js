/**
 * Smart Job Recommendation System AI - Client Application Scripts
 * Bento Grid & Spatial UI: Two-State Theme Switcher (Dark/Light), Presets, Sliders, and Interactive Actions
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Two-State Theme Switcher (Dark / Light)
    const savedTheme = localStorage.getItem('smart_job_rec_theme') || 'dark';
    applyTheme(savedTheme);

    const themeToggleBtn = document.getElementById('themeToggleBtn');
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', function () {
            const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            applyTheme(newTheme);
            localStorage.setItem('smart_job_rec_theme', newTheme);
        });
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        const iconSpan = document.getElementById('themeIcon');
        const textSpan = document.getElementById('themeText');
        if (iconSpan && textSpan) {
            if (theme === 'light') {
                iconSpan.className = 'bi bi-sun-fill text-warning';
                textSpan.textContent = 'Light';
            } else {
                iconSpan.className = 'bi bi-moon-stars-fill';
                iconSpan.style.color = '#00FF9D';
                textSpan.textContent = 'Dark';
            }
        }
    }

    // 2. Dynamic Min-Fit Filter Slider (Instant client-side card filtering)
    const fitSlider = document.getElementById('fitSlider');
    const fitSliderVal = document.getElementById('fitSliderVal');
    const jobCards = document.querySelectorAll('.job-rec-card');

    if (fitSlider && fitSliderVal) {
        fitSlider.addEventListener('input', function () {
            const minScore = parseFloat(this.value);
            fitSliderVal.textContent = minScore + '%';
            
            let visibleCount = 0;
            jobCards.forEach(card => {
                const cardScore = parseFloat(card.getAttribute('data-score') || '0');
                if (cardScore >= minScore) {
                    card.style.display = '';
                    visibleCount++;
                } else {
                    card.style.display = 'none';
                }
            });

            const countDisplay = document.getElementById('visibleJobsCount');
            if (countDisplay) {
                countDisplay.textContent = visibleCount;
            }
        });
    }

    // 3. Quick-Add Skill Pills
    const skillPillButtons = document.querySelectorAll('.skill-pill-btn, .skill-pill-interactive');
    const skillsTextarea = document.getElementById('id_skills') || document.querySelector('textarea[name="skills"]') || document.querySelector('input[name="skills"]');

    if (skillPillButtons.length > 0 && skillsTextarea) {
        skillPillButtons.forEach(btn => {
            btn.addEventListener('click', function () {
                const skillToAdd = this.getAttribute('data-skill');
                if (!skillToAdd) return;
                
                let current = skillsTextarea.value.trim();
                const currentSkills = current ? current.split(',').map(s => s.trim().toLowerCase()) : [];
                
                if (!currentSkills.includes(skillToAdd.toLowerCase())) {
                    if (current.length > 0 && !current.endsWith(',')) {
                        current += ', ';
                    } else if (current.length > 0) {
                        current += ' ';
                    }
                    skillsTextarea.value = current + skillToAdd;
                    this.classList.add('opacity-50');
                }
            });
        });
    }

    // 4. Interactive Weight Sliders (Page 6 Viva Feature)
    const wSkillsSlider = document.getElementById('sliderSkills');
    const wCosineSlider = document.getElementById('sliderCosine');
    const wLocSlider = document.getElementById('sliderLocation');

    function updateWeightDisplays() {
        if (!wSkillsSlider || !wCosineSlider || !wLocSlider) return;
        const ws = parseInt(wSkillsSlider.value);
        const wc = parseInt(wCosineSlider.value);
        const wl = parseInt(wLocSlider.value);
        const total = ws + wc + wl || 1;

        const pSkills = Math.round((ws / total) * 100);
        const pCosine = Math.round((wc / total) * 100);
        const pLoc = 100 - pSkills - pCosine;

        const valS = document.getElementById('valSkills');
        const valC = document.getElementById('valCosine');
        const valL = document.getElementById('valLocation');
        if (valS) valS.textContent = pSkills + '%';
        if (valC) valC.textContent = pCosine + '%';
        if (valL) valL.textContent = pLoc + '%';
    }

    if (wSkillsSlider && wCosineSlider && wLocSlider) {
        [wSkillsSlider, wCosineSlider, wLocSlider].forEach(slider => {
            slider.addEventListener('input', updateWeightDisplays);
        });
        updateWeightDisplays();
    }
});

/**
 * Loads predefined candidate profile presets for rapid testing and viva evaluation
 */
function loadCandidatePreset(presetType) {
    const presets = {
        'ai': {
            'role': 'Machine Learning Engineer',
            'skills': 'Python, Machine Learning, Scikit-Learn, PyTorch, Pandas, TF-IDF, NLP, SQL',
            'edu': 'B.Tech in Computer Science (II Year, AKTU)',
            'exp': 1.0,
            'loc': 'Bengaluru',
            'salary': '₹9.0 - ₹14.0 LPA',
            'bio': 'Passionate AI developer building production recommendation systems and NLP pipelines using Scikit-Learn, PyTorch, and TF-IDF.'
        },
        'python': {
            'role': 'Junior Python Developer',
            'skills': 'Python, Django, REST API, Git, SQL, OOP, PostgreSQL',
            'edu': 'B.Tech in Information Technology',
            'exp': 1.5,
            'loc': 'Noida',
            'salary': '₹5.5 - ₹7.5 LPA',
            'bio': 'Backend software developer experienced in creating secure REST APIs, database schemas, and unit testing.'
        },
        'react': {
            'role': 'Frontend React Developer',
            'skills': 'React.js, JavaScript, HTML, CSS, Redux, TailwindCSS, TypeScript',
            'edu': 'B.Tech Computer Science',
            'exp': 2.0,
            'loc': 'Remote',
            'salary': '₹6.0 - ₹9.0 LPA',
            'bio': 'Frontend UI/UX engineer passionate about modern bento grid web design, component architectures, and responsive web apps.'
        },
        'data': {
            'role': 'Data Analyst',
            'skills': 'SQL, Python, Excel, PowerBI, Tableau, Data Visualization, Statistics, Pandas',
            'edu': 'B.Sc in Data Science / Mathematics',
            'exp': 1.0,
            'loc': 'Delhi NCR',
            'salary': '₹5.0 - ₹7.5 LPA',
            'bio': 'Analytical thinker focused on extracting actionable business intelligence from complex SQL datasets and building PowerBI dashboards.'
        }
    };

    const data = presets[presetType];
    if (!data) return;

    const roleInput = document.getElementById('id_preferred_role') || document.querySelector('input[name="preferred_role"]');
    const skillsInput = document.getElementById('id_skills') || document.querySelector('textarea[name="skills"]');
    const eduInput = document.getElementById('id_education') || document.querySelector('input[name="education"]');
    const expInput = document.getElementById('id_experience_years') || document.querySelector('input[name="experience_years"]');
    const locInput = document.getElementById('id_preferred_location') || document.querySelector('input[name="preferred_location"]');
    const salInput = document.getElementById('id_expected_salary') || document.querySelector('input[name="expected_salary"]');
    const bioInput = document.getElementById('id_bio') || document.querySelector('textarea[name="bio"]');

    if (roleInput) roleInput.value = data.role;
    if (skillsInput) skillsInput.value = data.skills;
    if (eduInput) eduInput.value = data.edu;
    if (expInput) expInput.value = data.exp;
    if (locInput) locInput.value = data.loc;
    if (salInput) salInput.value = data.salary;
    if (bioInput) bioInput.value = data.bio;

    alert(`Loaded "${data.role}" profile preset! Click "Save Profile" to recalculate your recommendations.`);
}
