import os
import json
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory, g
from flask_cors import CORS
import google.generativeai as genai
from uuid import uuid4
from datetime import datetime
from typing import Dict, Any, List
from enum import Enum
from dataclasses import dataclass
import traceback

# Import Firebase authentication components
from firebase_config import FirebaseConfig
from auth_middleware import require_auth, optional_auth, get_current_user, get_current_user_id
from user_manager import UserSessionManager

# Validation system configuration
class ValidationMode(Enum):
    STRICT = "strict"
    MODERATE = "moderate"
    LENIENT = "lenient"

@dataclass
class ValidationConfig:
    mode: ValidationMode
    impossibility_penalty: int
    timeline_penalty: int
    feasibility_penalty: int
    conflict_penalty: int
    
    @classmethod
    def get_config(cls, mode: ValidationMode):
        configs = {
            ValidationMode.STRICT: cls(
                mode=ValidationMode.STRICT,
                impossibility_penalty=25,
                timeline_penalty=20,
                feasibility_penalty=15,
                conflict_penalty=15
            ),
            ValidationMode.MODERATE: cls(
                mode=ValidationMode.MODERATE,
                impossibility_penalty=20,
                timeline_penalty=15,
                feasibility_penalty=10,
                conflict_penalty=10
            ),
            ValidationMode.LENIENT: cls(
                mode=ValidationMode.LENIENT,
                impossibility_penalty=15,
                timeline_penalty=10,
                feasibility_penalty=5,
                conflict_penalty=5
            )
        }
        return configs.get(mode, configs[ValidationMode.MODERATE])

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.0-flash-lite")
PORT = int(os.getenv("PORT", 5000))

if not API_KEY:
    raise RuntimeError("Set GEMINI_API_KEY in .env before running.")

genai.configure(api_key=API_KEY)

app = Flask(__name__, static_folder="../frontend", static_url_path="/")
CORS(app)  # Enable CORS for development

# In-memory DB for demo (replace with MongoDB in production)
DB: Dict[str, Dict[str, Any]] = {}

# Initialize user session manager
user_manager = UserSessionManager(DB)

# ===== Prompt templates for 5-agent workflow =====
PROMPTS = {
    "problem_analysis": """You are the Problem Analysis Agent. 
Your task is to break down and analyze the raw problem statement(s) to understand scope, context, and intent.

Analyze the provided raw problem statement and provide a structured breakdown.

Output format:
PROBLEM SCOPE:
<clear description of what the problem encompasses>

CONTEXT:
<relevant background information and situational factors>

INTENT:
<what the stakeholders are trying to achieve>

KEY CHALLENGES:
- <challenge 1>
- <challenge 2>
- <challenge 3>""",

    "stakeholder_usecase": """You are the Stakeholder & Use Case Agent. 
Your task is to identify all stakeholders (who is involved/affected) and possible use cases (how the system will be used).

Based on the structured problem description, identify stakeholders and use cases.

Output format:
STAKEHOLDERS:
- <stakeholder role>: <brief description of their involvement>
- <stakeholder role>: <brief description of their involvement>
- <stakeholder role>: <brief description of their involvement>

USE CASES:
- <use case title>: <detailed description of how the system will be used>
- <use case title>: <detailed description of how the system will be used>
- <use case title>: <detailed description of how the system will be used>""",

    "requirements_extraction": """You are the Requirements Extraction Agent. 
Your task is to extract functional requirements (what the system should do) and constraints (limitations, rules, or conditions).

Based on the stakeholders and use cases, extract initial requirements and constraints.

Output format:
FUNCTIONAL REQUIREMENTS:
- <requirement>: <clear description of what the system must do>
- <requirement>: <clear description of what the system must do>
- <requirement>: <clear description of what the system must do>

CONSTRAINTS:
- <constraint type>: <specific limitation, rule, or condition>
- <constraint type>: <specific limitation, rule, or condition>
- <constraint type>: <specific limitation, rule, or condition>""",

    "requirements_refinement": """You are the Requirements Refinement Agent. 
Your task is to refine, organize, and remove ambiguities. Ensure requirements are clear, testable, and consistent.

Take the initial requirements and constraints and polish them into a well-defined document.

Output format:
REFINED FUNCTIONAL REQUIREMENTS:
- <ID>: <clear, testable, unambiguous requirement>
- <ID>: <clear, testable, unambiguous requirement>
- <ID>: <clear, testable, unambiguous requirement>

REFINED CONSTRAINTS:
- <constraint category>: <well-defined limitation with clear boundaries>
- <constraint category>: <well-defined limitation with clear boundaries>
- <constraint category>: <well-defined limitation with clear boundaries>

NON-FUNCTIONAL REQUIREMENTS:
- <performance/security/usability requirement>
- <performance/security/usability requirement>

ASSUMPTIONS:
- <assumption made during refinement>
- <assumption made during refinement>""",

    "validation_success": """You are the Enhanced Validation & Success Rate Agent. 
Your task is to perform comprehensive validation including feasibility, reality checks, and intelligent scoring.

VALIDATION PROCESS:
1. Reality Check: Identify any physical, biological, cognitive, or temporal impossibilities
2. Feasibility Analysis: Evaluate technical and practical feasibility
3. Conflict Detection: Find contradictions within requirements
4. Timeline Assessment: Validate realistic timeframes against industry standards
5. Intelligent Scoring: Calculate success rate with severity-based penalties

REALITY CHECK CRITERIA:
- Physical Laws: Requirements must not violate laws of physics
- Biological Constraints: Animals cannot perform human-specific cognitive tasks
- Cognitive Limitations: Learning timeframes must respect human/animal cognitive capacity
- Temporal Impossibilities: Timeframes must be realistic for the complexity involved

FEASIBILITY CRITERIA:
- Technical Feasibility: Must be achievable with current or near-future technology
- Resource Requirements: Must be reasonable for typical project constraints
- Scope Realism: Project scope must match available resources and timeline

SCORING PENALTIES:
- Physical/Biological Impossibilities: -25 points per major violation
- Unrealistic Timelines: -15 to -30 points based on severity
- Technical Infeasibility: -10 to -20 points based on complexity
- Logical Conflicts: -10 to -15 points per conflict

Output format:
REALITY VALIDATION:
PHYSICAL CONSTRAINTS: <check for physics violations>
BIOLOGICAL CONSTRAINTS: <check for animal/human capability violations>
COGNITIVE CONSTRAINTS: <check for learning/skill acquisition realism>
TEMPORAL CONSTRAINTS: <check for timeline realism>

FEASIBILITY ANALYSIS:
TECHNICAL FEASIBILITY: <assessment of technical achievability>
RESOURCE FEASIBILITY: <assessment of resource requirements>
SCOPE FEASIBILITY: <assessment of scope vs constraints>

CONFLICT DETECTION:
LOGICAL CONFLICTS: <identify contradictory requirements>
RESOURCE CONFLICTS: <identify competing resource needs>
PRIORITY CONFLICTS: <identify conflicting priorities>

TIMELINE ASSESSMENT:
DEVELOPMENT TIME: <realistic timeframe assessment>
LEARNING CURVES: <skill acquisition time assessment>
COMPLEXITY FACTORS: <complexity scaling considerations>

SUCCESS RATE CALCULATION:
BASE SCORE: 100
REALITY PENALTIES: <list specific penalties applied>
FEASIBILITY PENALTIES: <list specific penalties applied>
CONFLICT PENALTIES: <list specific penalties applied>
TIMELINE PENALTIES: <list specific penalties applied>
FINAL SUCCESS RATE: <calculated percentage>%

DETAILED JUSTIFICATION:
<comprehensive explanation of score calculation and reasoning>

IMPOSSIBILITIES IDENTIFIED:
- <specific impossibility with category and explanation>
- <specific impossibility with category and explanation>

REALISTIC ALTERNATIVES:
- <alternative approach that addresses same need>
- <alternative approach that addresses same need>

RECOMMENDATIONS:
- <actionable recommendation for improvement>
- <actionable recommendation for improvement>

FINAL ASSESSMENT:
<overall evaluation considering all validation aspects>""",

    # Enhanced validation component prompts
    "reality_validator": """You are the Reality Validator Agent.
Your task is to identify physical, biological, cognitive, and temporal impossibilities in requirements.

VALIDATION CATEGORIES:
1. PHYSICAL IMPOSSIBILITIES: Requirements that violate laws of physics
2. BIOLOGICAL IMPOSSIBILITIES: Requirements that exceed animal/human biological capabilities
3. COGNITIVE IMPOSSIBILITIES: Requirements that exceed learning/cognitive capacity
4. TEMPORAL IMPOSSIBILITIES: Requirements with unrealistic timeframes

EXAMPLES OF IMPOSSIBILITIES:
- Animals performing human-specific cognitive tasks (e.g., dogs using calculators)
- Learning complex skills in impossibly short timeframes
- Violating conservation of energy or other physical laws
- Exceeding known biological or cognitive limits

Output format:
PHYSICAL VALIDATION:
<assessment of physics compliance>

BIOLOGICAL VALIDATION:
<assessment of biological capability limits>

COGNITIVE VALIDATION:
<assessment of learning/cognitive realism>

TEMPORAL VALIDATION:
<assessment of timeline realism>

IMPOSSIBILITIES DETECTED:
- <impossibility type>: <specific issue and explanation>
- <impossibility type>: <specific issue and explanation>

SEVERITY ASSESSMENT:
<overall severity rating: CRITICAL/HIGH/MEDIUM/LOW>""",

    "feasibility_analyzer": """You are the Feasibility Analyzer Agent.
Your task is to evaluate technical feasibility, resource requirements, and scope realism.

ANALYSIS AREAS:
1. TECHNICAL FEASIBILITY: Can this be built with current/near-future technology?
2. RESOURCE FEASIBILITY: Are resource requirements realistic?
3. SCOPE FEASIBILITY: Is the scope manageable given constraints?

EVALUATION CRITERIA:
- Current technology limitations
- Industry standard development times
- Typical resource availability
- Complexity scaling factors

Output format:
TECHNICAL FEASIBILITY:
<assessment of technical achievability>

RESOURCE FEASIBILITY:
<assessment of resource requirements>

SCOPE FEASIBILITY:
<assessment of scope manageability>

FEASIBILITY ISSUES:
- <issue type>: <specific concern and impact>
- <issue type>: <specific concern and impact>

FEASIBILITY RATING:
<overall rating: HIGH/MEDIUM/LOW>""",

    "conflict_detector": """You are the Conflict Detector Agent.
Your task is to identify contradictions, inconsistencies, and conflicts within requirements.

CONFLICT TYPES:
1. LOGICAL CONFLICTS: Mutually exclusive requirements
2. RESOURCE CONFLICTS: Requirements competing for same resources
3. TIMELINE CONFLICTS: Overlapping critical dependencies
4. PRIORITY CONFLICTS: Incompatible importance levels

Output format:
LOGICAL CONFLICTS:
<identification of contradictory requirements>

RESOURCE CONFLICTS:
<identification of resource competition>

TIMELINE CONFLICTS:
<identification of scheduling conflicts>

PRIORITY CONFLICTS:
<identification of conflicting priorities>

CONFLICTS DETECTED:
- <conflict type>: <specific conflict and impact>
- <conflict type>: <specific conflict and impact>

CONFLICT SEVERITY:
<overall severity: HIGH/MEDIUM/LOW>""",

    "timeline_assessor": """You are the Timeline Assessor Agent.
Your task is to evaluate timeline realism against industry standards and complexity factors.

ASSESSMENT FACTORS:
1. INDUSTRY STANDARDS: Typical development timeframes
2. LEARNING CURVES: Skill acquisition time requirements
3. COMPLEXITY SCALING: How complexity affects timeline
4. RISK BUFFERS: Appropriate contingency time

TIMELINE CATEGORIES:
- Software Development: Weeks to years depending on complexity
- Learning/Training: Days to years depending on skill complexity
- Research/Innovation: Months to years for breakthrough requirements
- Implementation/Deployment: Days to months depending on scope

Output format:
DEVELOPMENT TIME ASSESSMENT:
<evaluation of development timeline realism>

LEARNING CURVE ASSESSMENT:
<evaluation of skill acquisition timeframes>

COMPLEXITY SCALING:
<assessment of how complexity affects timeline>

TIMELINE ISSUES:
- <issue type>: <specific timeline concern>
- <issue type>: <specific timeline concern>

TIMELINE REALISM:
<overall rating: REALISTIC/OPTIMISTIC/UNREALISTIC>""",

    # New prompt for extending requirements
    "extend_analysis": """You are the Extension Analysis Agent.
Your task is to merge and analyze additional requirements with existing requirements analysis.

You will receive:
1. Previous requirements analysis (from a completed 5-agent run)
2. New additional requirements to be integrated
3. Optional additional business objectives

Your goal is to create a comprehensive combined analysis that:
- Preserves the valuable insights from the previous analysis
- Seamlessly integrates the new requirements
- Identifies any conflicts or overlaps
- Provides a unified problem statement for re-processing

Output format:
COMBINED PROBLEM STATEMENT:
<unified problem statement that includes both original and additional requirements>

INTEGRATION ANALYSIS:
- Overlaps identified: <any overlapping requirements>
- Conflicts identified: <any conflicting requirements>
- New scope additions: <what new areas are being addressed>

COMBINED BUSINESS OBJECTIVES:
<merged business objectives from original and additional inputs>

RECOMMENDED APPROACH:
<brief recommendation on how the combined requirements should be processed>"""
}


# ===== Helper: call Gemini =====
def call_gemini(prompt: str, system_instruction: str = "", max_tokens: int = 600) -> str:
    """
    Calls the Gemini model and returns text response.
    Enhanced with better error handling and response parsing.
    """
    try:
        if system_instruction:
            model = genai.GenerativeModel(
                MODEL_NAME,
                system_instruction=system_instruction
            )
            full_prompt = prompt
        else:
            model = genai.GenerativeModel(MODEL_NAME)
            full_prompt = prompt
        
        response = model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=0.3,
                top_p=0.8,
                top_k=40
            )
        )
        
        if hasattr(response, 'text') and response.text:
            return response.text.strip()
        elif hasattr(response, 'candidates') and response.candidates:
            for candidate in response.candidates:
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        text = candidate.content.parts[0].text
                        if text:
                            return text.strip()
        
        if hasattr(response, 'prompt_feedback'):
            feedback = response.prompt_feedback
            if hasattr(feedback, 'block_reason'):
                return f"Content blocked: {feedback.block_reason}"
        
        return "No valid response generated"
        
    except Exception as e:
        error_msg = f"Gemini API Error: {str(e)}"
        print(f"{error_msg}\nFull traceback: {traceback.format_exc()}")
        return f"Error generating response: {str(e)}"


# ===== Enhanced Validation System =====
def run_enhanced_validation(original_input: str, business_objectives: str, refined_requirements: str, validation_mode: ValidationMode = ValidationMode.MODERATE) -> Dict[str, Any]:
    """
    Run the enhanced multi-component validation system
    """
    try:
        config = ValidationConfig.get_config(validation_mode)
        validation_results = {}
        
        # Prepare common context for all validation components
        validation_context = f"""Original Requirements:
'''{original_input}'''

Business Objectives:
{business_objectives if business_objectives else 'Not specified'}

Refined Requirements:
'''{refined_requirements}'''

Validation Mode: {validation_mode.value.upper()}"""

        # 1. Reality Validation
        print("Running Reality Validator...")
        reality_output = call_gemini(validation_context, PROMPTS['reality_validator'], max_tokens=800)
        validation_results['reality_validation'] = reality_output

        # 2. Feasibility Analysis
        print("Running Feasibility Analyzer...")
        feasibility_output = call_gemini(validation_context, PROMPTS['feasibility_analyzer'], max_tokens=800)
        validation_results['feasibility_analysis'] = feasibility_output

        # 3. Conflict Detection
        print("Running Conflict Detector...")
        conflict_output = call_gemini(validation_context, PROMPTS['conflict_detector'], max_tokens=800)
        validation_results['conflict_detection'] = conflict_output

        # 4. Timeline Assessment
        print("Running Timeline Assessor...")
        timeline_output = call_gemini(validation_context, PROMPTS['timeline_assessor'], max_tokens=800)
        validation_results['timeline_assessment'] = timeline_output

        # 5. Intelligent Scoring and Final Validation
        print("Running Enhanced Validation & Scoring...")
        final_validation_context = f"""{validation_context}

COMPONENT VALIDATION RESULTS:

Reality Validation:
{reality_output}

Feasibility Analysis:
{feasibility_output}

Conflict Detection:
{conflict_output}

Timeline Assessment:
{timeline_output}

Validation Configuration:
Mode: {validation_mode.value.upper()}
Impossibility Penalty: {config.impossibility_penalty} points
Timeline Penalty: {config.timeline_penalty} points
Feasibility Penalty: {config.feasibility_penalty} points
Conflict Penalty: {config.conflict_penalty} points"""

        final_validation = call_gemini(final_validation_context, PROMPTS['validation_success'], max_tokens=1200)
        validation_results['final_validation'] = final_validation

        # Combine all results
        combined_result = {
            'validation_mode': validation_mode.value,
            'validation_config': {
                'impossibility_penalty': config.impossibility_penalty,
                'timeline_penalty': config.timeline_penalty,
                'feasibility_penalty': config.feasibility_penalty,
                'conflict_penalty': config.conflict_penalty
            },
            'component_results': {
                'reality_validation': reality_output,
                'feasibility_analysis': feasibility_output,
                'conflict_detection': conflict_output,
                'timeline_assessment': timeline_output
            },
            'final_validation': final_validation,
            'enhanced_validation': True
        }

        return combined_result

    except Exception as e:
        print(f"Enhanced validation failed: {str(e)}")
        # Fallback to original validation
        fallback_prompt = f"""Original problem statement:
'''{original_input}'''

Business objectives:
{business_objectives if business_objectives else 'Not specified'}

Refined requirements and constraints:
'''{refined_requirements}'''

Cross-check these refined requirements against the original problem and assess success."""
        
        fallback_result = call_gemini(fallback_prompt, PROMPTS["validation_success"], max_tokens=1000)
        
        return {
            'validation_mode': validation_mode.value,
            'enhanced_validation': False,
            'fallback_used': True,
            'fallback_reason': str(e),
            'final_validation': fallback_result
        }


# ===== 5-Agent Pipeline =====
def run_pipeline(raw_input: str, business_objectives: str = "", base_run_info: Dict = None, user_id: str = None, validation_mode: ValidationMode = ValidationMode.MODERATE) -> Dict[str, Any]:
    run_id = str(uuid4())
    timestamp = datetime.utcnow().isoformat() + "Z"
    
    # Initialize run record
    DB[run_id] = {
        "id": run_id,
        "user_id": user_id,  # Associate with authenticated user
        "created_at": timestamp,
        "input": raw_input,
        "business_objectives": business_objectives,
        "base_run_id": base_run_info.get("id") if base_run_info else None,
        "is_extension": bool(base_run_info),
        "history": [],
        "final": None,
        "status": "processing"
    }

    try:
        print(f"Starting 5-agent pipeline {run_id}" + (" (extension)" if base_run_info else ""))
        
        # 1) Problem Analysis Agent: Analyze raw problem statements
        print("Running Problem Analysis Agent...")
        problem_prompt = f"""Raw problem statement(s):
'''{raw_input}'''

Business objectives (if provided):
{business_objectives if business_objectives else 'Not specified'}"""
        
        problem_output = call_gemini(problem_prompt, PROMPTS['problem_analysis'], max_tokens=800)
        DB[run_id]["history"].append({
            "agent": "problem_analysis", 
            "output": problem_output,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })

        # 2) Stakeholder & Use Case Agent: Identify stakeholders and use cases
        print("Running Stakeholder & Use Case Agent...")
        stakeholder_prompt = f"""Structured problem description:
'''{problem_output}'''"""
        
        stakeholder_output = call_gemini(stakeholder_prompt, PROMPTS['stakeholder_usecase'], max_tokens=900)
        DB[run_id]["history"].append({
            "agent": "stakeholder_usecase", 
            "output": stakeholder_output,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })

        # 3) Requirements Extraction Agent: Extract functional requirements and constraints
        print("Running Requirements Extraction Agent...")
        extraction_prompt = f"""Stakeholders and use cases:
'''{stakeholder_output}'''

Original problem context:
'''{problem_output[:500]}...'''"""
        
        extraction_output = call_gemini(extraction_prompt, PROMPTS["requirements_extraction"], max_tokens=1000)
        DB[run_id]["history"].append({
            "agent": "requirements_extraction", 
            "output": extraction_output,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })

        # 4) Requirements Refinement Agent: Polish and organize requirements
        print("Running Requirements Refinement Agent...")
        refinement_prompt = f"""Initial requirements and constraints:
'''{extraction_output}'''

Context for refinement:
Stakeholders: {stakeholder_output[:300]}...
Problem scope: {problem_output[:300]}..."""
        
        refinement_output = call_gemini(refinement_prompt, PROMPTS["requirements_refinement"], max_tokens=1200)
        DB[run_id]["history"].append({
            "agent": "requirements_refinement", 
            "output": refinement_output,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })

        # 5) Enhanced Validation & Success Rate Agent: Multi-component validation
        print("Running Enhanced Validation & Success Rate Agent...")
        validation_results = run_enhanced_validation(
            raw_input, 
            business_objectives, 
            refinement_output, 
            validation_mode
        )
        
        # Store the enhanced validation results
        DB[run_id]["history"].append({
            "agent": "enhanced_validation", 
            "output": validation_results,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
        
        # Extract the final validation text for backward compatibility
        validation_output = validation_results.get('final_validation', 'Enhanced validation completed')

        # Compose final result
        final = {
            "id": run_id,
            "problem_analysis": problem_output,
            "stakeholder_usecase": stakeholder_output,
            "requirements_extraction": extraction_output,
            "requirements_refinement": refinement_output,
            "validation_success": validation_output,
            "enhanced_validation": validation_results,  # Include full enhanced validation results
            "validation_mode": validation_mode.value,
            "created_at": timestamp,
            "input_summary": raw_input[:200] + "..." if len(raw_input) > 200 else raw_input,
            "workflow_version": "5-agent-enhanced" + ("-extended" if base_run_info else ""),
            "base_run_id": base_run_info.get("id") if base_run_info else None,
            "is_extension": bool(base_run_info)
        }
        
        DB[run_id]["final"] = final
        DB[run_id]["status"] = "completed"
        
        print(f"5-agent pipeline {run_id} completed successfully")
        return final
        
    except Exception as e:
        error_msg = str(e)
        print(f"Pipeline {run_id} failed: {error_msg}\n{traceback.format_exc()}")
        
        DB[run_id]["error"] = error_msg
        DB[run_id]["status"] = "error"
        raise e


# ===== Extension Pipeline =====
def run_extension_pipeline(base_run_id: str, additional_requirements: str, additional_business_objectives: str = "", validation_mode: ValidationMode = ValidationMode.MODERATE) -> Dict[str, Any]:
    """
    Extends existing requirements by combining them with new requirements
    and running them through the 5-agent pipeline again.
    """
    # Get base run data
    base_run = DB.get(base_run_id)
    if not base_run:
        raise ValueError(f"Base run {base_run_id} not found")
    
    if not base_run.get("final"):
        raise ValueError(f"Base run {base_run_id} is not completed")
    
    base_final = base_run["final"]
    
    try:
        print(f"Starting extension pipeline based on {base_run_id}")
        
        # First, use the Extension Analysis Agent to combine requirements
        extension_prompt = f"""PREVIOUS REQUIREMENTS ANALYSIS:
Original Input: {base_run.get('input', '')}
Business Objectives: {base_run.get('business_objectives', 'Not specified')}

Problem Analysis: {base_final.get('problem_analysis', '')}
Requirements Refinement: {base_final.get('requirements_refinement', '')}

ADDITIONAL REQUIREMENTS TO INTEGRATE:
{additional_requirements}

ADDITIONAL BUSINESS OBJECTIVES:
{additional_business_objectives if additional_business_objectives else 'Not specified'}

Please analyze and combine these requirements."""
        
        extension_analysis = call_gemini(extension_prompt, PROMPTS['extend_analysis'], max_tokens=1000)
        
        # Extract the combined problem statement from the analysis
        # Look for the "COMBINED PROBLEM STATEMENT:" section
        combined_input = additional_requirements  # Fallback
        if "COMBINED PROBLEM STATEMENT:" in extension_analysis:
            parts = extension_analysis.split("COMBINED PROBLEM STATEMENT:")
            if len(parts) > 1:
                # Get text until the next section or end
                combined_section = parts[1].split("INTEGRATION ANALYSIS:")[0].strip()
                if combined_section:
                    combined_input = combined_section
        
        # Combine business objectives
        combined_business = ""
        if base_run.get('business_objectives'):
            combined_business = base_run['business_objectives']
        if additional_business_objectives:
            if combined_business:
                combined_business += "; " + additional_business_objectives
            else:
                combined_business = additional_business_objectives
        
        # Store extension analysis for reference
        extension_info = {
            "extension_analysis": extension_analysis,
            "original_run_id": base_run_id,
            "additional_requirements": additional_requirements,
            "additional_business_objectives": additional_business_objectives
        }
        
        # Get user_id from base run for the extension
        base_user_id = base_run.get("user_id")
        
        # Run the full 5-agent pipeline with combined requirements
        result = run_pipeline(combined_input, combined_business, base_run, user_id=base_user_id, validation_mode=validation_mode)
        
        # Add extension metadata to the result
        result["extension_info"] = extension_info
        
        # Update the DB entry with extension info
        DB[result["id"]]["extension_info"] = extension_info
        
        print(f"Extension pipeline completed successfully: {result['id']}")
        return result
        
    except Exception as e:
        print(f"Extension pipeline failed: {str(e)}\n{traceback.format_exc()}")
        raise e


# ===== REST endpoints =====
@app.route("/api/submit", methods=["POST"])
@require_auth
def submit():
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
            
        data = request.json or {}
        raw = data.get("requirements", "").strip()
        business_obj = data.get("business_objectives", "").strip()
        validation_mode_str = data.get("validation_mode", "moderate").lower()
        
        # Parse validation mode
        try:
            validation_mode = ValidationMode(validation_mode_str)
        except ValueError:
            validation_mode = ValidationMode.MODERATE
        
        if not raw:
            return jsonify({"error": "requirements text is required"}), 400
        
        if len(raw) > 10000:
            return jsonify({"error": "requirements text too long (max 10000 characters)"}), 400

        # Get current user and create/update user profile
        current_user = get_current_user()
        user_id = get_current_user_id()
        
        # Create or update user profile
        user_manager.create_or_update_user(current_user)

        result = run_pipeline(raw, business_obj, user_id=user_id, validation_mode=validation_mode)
        return jsonify({
            "ok": True, 
            "id": result["id"], 
            "result": result,
            "message": "Enhanced 5-agent pipeline completed successfully",
            "validation_mode": validation_mode.value,
            "enhanced_validation": result.get("enhanced_validation", {}).get("enhanced_validation", False),
            "user": {
                "uid": current_user["uid"],
                "email": current_user["email"]
            }
        }), 200
        
    except Exception as e:
        print(f"Error in submit endpoint: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            "ok": False, 
            "error": str(e),
            "message": "Pipeline execution failed"
        }), 500


@app.route("/api/extend", methods=["POST"])
@require_auth
def extend_requirements():
    """
    Extend existing requirements by building upon a previous run
    """
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
            
        data = request.json or {}
        base_run_id = data.get("base_run_id", "").strip()
        additional_requirements = data.get("additional_requirements", "").strip()
        additional_business_objectives = data.get("additional_business_objectives", "").strip()
        validation_mode_str = data.get("validation_mode", "moderate").lower()
        
        # Parse validation mode
        try:
            validation_mode = ValidationMode(validation_mode_str)
        except ValueError:
            validation_mode = ValidationMode.MODERATE
        
        # Get current user
        current_user = get_current_user()
        user_id = get_current_user_id()
        
        # Validation
        if not base_run_id:
            return jsonify({"error": "base_run_id is required"}), 400
            
        if not additional_requirements:
            return jsonify({"error": "additional_requirements text is required"}), 400
        
        if len(additional_requirements) > 5000:
            return jsonify({"error": "additional_requirements text too long (max 5000 characters)"}), 400
        
        # Check if base run exists and user owns it
        if not user_manager.user_owns_run(user_id, base_run_id):
            return jsonify({"error": "Base run not found or access denied"}), 404
        
        base_run = user_manager.get_user_run(user_id, base_run_id)
        if not base_run:
            return jsonify({"error": f"Base run {base_run_id} not found"}), 404
            
        if base_run.get("status") != "completed":
            return jsonify({"error": f"Base run {base_run_id} is not completed (status: {base_run.get('status')})"}), 400
        
        if not base_run.get("final"):
            return jsonify({"error": f"Base run {base_run_id} has no final results"}), 400

        # Run extension pipeline
        result = run_extension_pipeline(base_run_id, additional_requirements, additional_business_objectives, validation_mode)
        
        return jsonify({
            "ok": True, 
            "id": result["id"], 
            "result": result,
            "message": "Extended requirements processed successfully",
            "base_run_id": base_run_id,
            "extension_info": result.get("extension_info", {}),
            "user": {
                "uid": current_user["uid"],
                "email": current_user["email"]
            }
        }), 200
        
    except ValueError as e:
        return jsonify({
            "ok": False, 
            "error": str(e),
            "message": "Invalid request data"
        }), 400
        
    except Exception as e:
        print(f"Error in extend endpoint: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            "ok": False, 
            "error": str(e),
            "message": "Extension pipeline execution failed"
        }), 500


@app.route("/api/result/<run_id>", methods=["GET"])
@require_auth
def get_result(run_id):
    try:
        if not run_id:
            return jsonify({"error": "run_id is required"}), 400
        
        user_id = get_current_user_id()
        
        # Check if user owns the run
        if not user_manager.user_owns_run(user_id, run_id):
            return jsonify({"error": "Run not found or access denied"}), 404
        
        item = user_manager.get_user_run(user_id, run_id)
        if not item:
            return jsonify({"error": "run_id not found"}), 404
            
        if "error" in item:
            return jsonify({
                "error": f"Processing failed: {item['error']}",
                "status": "error"
            }), 500
            
        if not item.get("final"):
            return jsonify({
                "message": "Processing not completed", 
                "status": item.get("status", "processing")
            }), 202
            
        return jsonify(item["final"]), 200
        
    except Exception as e:
        print(f"Error in get_result: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/history/<run_id>", methods=["GET"])
@require_auth
def get_history(run_id):
    """Get the full processing history for a run"""
    try:
        if not run_id:
            return jsonify({"error": "run_id is required"}), 400
        
        user_id = get_current_user_id()
        
        # Check if user owns the run
        if not user_manager.user_owns_run(user_id, run_id):
            return jsonify({"error": "Run not found or access denied"}), 404
        
        item = user_manager.get_user_run(user_id, run_id)
        if not item:
            return jsonify({"error": "run_id not found"}), 404
            
        return jsonify({
            "id": run_id,
            "created_at": item["created_at"],
            "input": item["input"],
            "business_objectives": item["business_objectives"],
            "base_run_id": item.get("base_run_id"),
            "is_extension": item.get("is_extension", False),
            "extension_info": item.get("extension_info"),
            "history": item["history"],
            "final": item.get("final"),
            "error": item.get("error"),
            "status": item.get("status", "unknown")
        }), 200
        
    except Exception as e:
        print(f"Error in get_history: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/runs", methods=["GET"])
@require_auth
def list_runs():
    """List all processing runs for the authenticated user"""
    try:
        user_id = get_current_user_id()
        runs = user_manager.get_user_runs(user_id)
        
        return jsonify({"runs": runs, "total": len(runs)}), 200
        
    except Exception as e:
        print(f"Error in list_runs: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/delete/<run_id>", methods=["DELETE"])
@require_auth
def delete_run(run_id):
    """Delete a specific run if user owns it"""
    try:
        if not run_id:
            return jsonify({"error": "run_id is required"}), 400
        
        user_id = get_current_user_id()
        
        if not user_manager.delete_user_run(user_id, run_id):
            return jsonify({"error": "Run not found or access denied"}), 404
            
        return jsonify({"message": "Run deleted successfully"}), 200
        
    except Exception as e:
        print(f"Error in delete_run: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


# ===== Health check endpoint =====
# ===== User Management endpoints =====
@app.route("/api/user/profile", methods=["GET"])
@require_auth
def get_user_profile():
    """Get current user profile and statistics"""
    try:
        current_user = get_current_user()
        user_id = get_current_user_id()
        
        # Get or create user profile
        user = user_manager.create_or_update_user(current_user)
        
        # Get user statistics
        stats = user_manager.get_user_stats(user_id)
        
        return jsonify({
            "profile": user.to_dict(),
            "stats": stats
        }), 200
        
    except Exception as e:
        print(f"Error in get_user_profile: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/user/preferences", methods=["GET", "POST"])
@require_auth
def user_preferences():
    """Get or update user preferences"""
    try:
        user_id = get_current_user_id()
        
        if request.method == "GET":
            user = user_manager.get_user(user_id)
            if user:
                return jsonify({"preferences": user.preferences}), 200
            else:
                return jsonify({"preferences": {}}), 200
                
        elif request.method == "POST":
            if not request.is_json:
                return jsonify({"error": "Content-Type must be application/json"}), 400
            
            preferences = request.json or {}
            success = user_manager.update_user_preferences(user_id, preferences)
            
            if success:
                return jsonify({"message": "Preferences updated successfully"}), 200
            else:
                return jsonify({"error": "Failed to update preferences"}), 500
        
    except Exception as e:
        print(f"Error in user_preferences: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/auth/verify", methods=["POST"])
@require_auth
def verify_auth():
    """Verify authentication token and return user info"""
    try:
        current_user = get_current_user()
        user_id = get_current_user_id()
        
        # Create or update user profile
        user = user_manager.create_or_update_user(current_user)
        
        return jsonify({
            "authenticated": True,
            "user": {
                "uid": current_user["uid"],
                "email": current_user["email"],
                "displayName": current_user.get("name"),
                "photoURL": current_user.get("picture"),
                "emailVerified": current_user.get("email_verified", False)
            },
            "profile": user.to_dict()
        }), 200
        
    except Exception as e:
        print(f"Error in verify_auth: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "model": MODEL_NAME,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "total_runs": len([k for k in DB.keys() if k != 'users']),
        "total_users": len(DB.get('users', {})),
        "version": "2.3.0",
        "workflow": "5-agent-enhanced",
        "validation_modes": ["strict", "moderate", "lenient"],
        "features": ["enhanced_validation", "extend_requirements", "pdf_export", "firebase_auth", "user_management"]
    }), 200


# ===== Error handlers =====
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_error(error):
    print(f"Internal server error: {str(error)}")
    return jsonify({"error": "Internal server error"}), 500


# ===== Serve frontend files =====
# ===== Frontend serving routes =====
@app.route("/")
def index():
    """Serve the main application"""
    try:
        return send_from_directory(app.static_folder, "index.html")
    except Exception as e:
        print(f"Error serving index: {str(e)}")
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>5-Agent Requirements Processing</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; max-width: 900px; }}
                h1 {{ color: #333; }}
                .error {{ background: #ffe6e6; padding: 20px; border-radius: 8px; border-left: 4px solid #ff4444; }}
            </style>
        </head>
        <body>
            <h1>🤖 5-Agent Requirements Processing Server</h1>
            <div class="error">
                <p><strong>Frontend files not found.</strong></p>
                <p>Please ensure the frontend directory exists with index.html</p>
                <p>Current static folder: {app.static_folder}</p>
                <p>Error: {str(e)}</p>
            </div>
            <p>API is available at <a href="/api/health">/api/health</a></p>
        </body>
        </html>
        """, 404

@app.route("/auth")
@app.route("/auth.html")
def auth_page():
    """Serve authentication page"""
    try:
        return send_from_directory(app.static_folder, "auth.html")
    except Exception as e:
        print(f"Error serving auth page: {str(e)}")
        return jsonify({"error": "Authentication page not found", "details": str(e)}), 404

@app.route("/debug")
@app.route("/debug.html")
def debug_page():
    """Serve debug page for authentication testing"""
    try:
        return send_from_directory(app.static_folder, "debug.html")
    except Exception as e:
        print(f"Error serving debug page: {str(e)}")
        return jsonify({"error": "Debug page not found", "details": str(e)}), 404

# Catch-all route for any other files (CSS, JS, images, etc.)
@app.route("/<path:filename>")
def serve_static_files(filename):
    """Serve any static file from the frontend directory"""
    try:
        return send_from_directory(app.static_folder, filename)
    except Exception as e:
        print(f"Error serving static file {filename}: {str(e)}")
        return jsonify({"error": f"File {filename} not found", "details": str(e)}), 404


if __name__ == "__main__":
    print("=" * 70)
    print(f"🚀 Starting 5-Agent Requirements Processing Server")
    print(f"📍 Port: {PORT}")
    print(f"🤖 Model: {MODEL_NAME}")
    print(f"📁 Static folder: {app.static_folder}")
    print(f"📁 Absolute static path: {os.path.abspath(app.static_folder)}")
    print("=" * 70)
    
    # Check if frontend files exist
    frontend_path = app.static_folder
    if os.path.exists(frontend_path):
        print(f"✅ Frontend directory found: {os.path.abspath(frontend_path)}")
        files = os.listdir(frontend_path)
        print(f"📄 Frontend files: {', '.join(files)}")
    else:
        print(f"❌ Frontend directory not found: {os.path.abspath(frontend_path)}")
    
    print("\n🌐 Available URLs:")
    print(f"  📄 Main App: http://localhost:{PORT}/")
    print(f"  🔐 Auth Page: http://localhost:{PORT}/auth")
    print(f"  🐛 Debug Page: http://localhost:{PORT}/debug")
    print(f"  🔧 API Health: http://localhost:{PORT}/api/health")
    
    print("\n🔹 5-Agent Workflow:")
    print("  1️⃣  Problem Analysis Agent      - Analyzes problem statements")
    print("  2️⃣  Stakeholder & Use Case Agent - Identifies stakeholders/use cases")
    print("  3️⃣  Requirements Extraction Agent - Extracts functional requirements")
    print("  4️⃣  Requirements Refinement Agent - Polishes and organizes")
    print("  5️⃣  Validation & Success Agent   - Validates with success rate")
    
    print("\n🔧 Available API endpoints:")
    print("  POST   /api/submit           - Submit problem statements")
    print("  POST   /api/extend           - Extend existing requirements")
    print("  GET    /api/result/<run_id>  - Get result")
    print("  GET    /api/history/<run_id> - Get history")
    print("  GET    /api/runs             - List all runs")
    print("  DELETE /api/delete/<run_id>  - Delete run")
    print("  GET    /api/health           - Health check")
    
    print("\n🎯 Ready to process requirements with 5-agent workflow!")
    print("✨ Enhanced validation system with intelligent scoring")
    print("=" * 70)
    
    app.run(host="0.0.0.0", port=PORT, debug=True, threaded=True)